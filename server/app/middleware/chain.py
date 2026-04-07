"""
10-step middleware chain.

Steps 1-3 run as FastAPI Depends (auth/tenant/RBAC).
Steps 4 (input guardrail), 7 (rate limit) run in this middleware for POST requests.
Steps 9-10 run AFTER the response is generated.
Step 8 is the core business logic (the route handler itself).
"""

import json
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response, StreamingResponse
from loguru import logger

from app.middleware.input_guardrail import check_input_safety
from app.middleware.output_guardrail import check_output_safety
from app.middleware.rate_limit import check_rate_limit


class VelaMiddlewareChain(BaseHTTPMiddleware):
    """Single middleware that orchestrates the 10-step chain."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start = time.time()

        request.state.request_id = request_id

        # ④ Input guardrail (POST body size + content check)
        if request.method == "POST":
            content_length = request.headers.get("content-length")
            if content_length:
                try:
                    if int(content_length) > 1_000_000:
                        return Response(
                            content='{"detail":"Request body too large"}',
                            status_code=413,
                            media_type="application/json",
                        )
                except ValueError:
                    pass

            if "/chat" in request.url.path or "/query" in request.url.path:
                try:
                    body = await request.body()
                    if body:
                        body_json = json.loads(body)
                        message = body_json.get("message", "")
                        if message:
                            safe, reason = check_input_safety(message)
                            if not safe:
                                return Response(
                                    content=json.dumps({"detail": f"输入安全检查失败: {reason}"}),
                                    status_code=400,
                                    media_type="application/json",
                                )
                except (json.JSONDecodeError, UnicodeDecodeError):
                    pass

        # ⑦ Rate limiting — extract user_id from JWT if present
        if request.method in ("POST", "PUT", "DELETE"):
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                try:
                    from app.core.auth.auth import decode_token
                    payload = decode_token(auth_header[7:])
                    if payload:
                        user_id = payload.get("sub", "anonymous")
                        if not check_rate_limit(user_id):
                            return Response(
                                content='{"detail":"请求过于频繁，请稍后重试"}',
                                status_code=429,
                                media_type="application/json",
                            )
                except Exception:
                    pass

        # ⑧ Core business execution
        response = await call_next(request)

        # ⑨ Output safety — scan non-streaming JSON responses for PII
        if (
            response.status_code == 200
            and isinstance(response, Response)
            and not isinstance(response, StreamingResponse)
            and "application/json" in (response.headers.get("content-type") or "")
        ):
            try:
                body_bytes = b""
                async for chunk in response.body_iterator:
                    body_bytes += chunk if isinstance(chunk, bytes) else chunk.encode()

                body_text = body_bytes.decode("utf-8", errors="replace")
                is_safe, issues = check_output_safety(body_text)
                if not is_safe:
                    logger.warning(f"[{request_id}] PII detected in response: {issues}")

                response = Response(
                    content=body_bytes,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=response.media_type,
                )
            except Exception as e:
                logger.debug(f"[{request_id}] Output PII scan skipped: {e}")

        # ⑩ Audit & metering
        elapsed = round((time.time() - start) * 1000, 1)
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} → {response.status_code} ({elapsed}ms)"
        )

        response.headers["X-Request-Id"] = request_id
        return response
