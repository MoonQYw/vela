"""Lightweight Prometheus metrics endpoint.

Exposes basic counters without requiring the full prometheus_client library.
If prometheus_client is installed, uses it; otherwise provides a minimal
text-based /metrics endpoint.
"""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Any

from starlette.requests import Request
from starlette.responses import PlainTextResponse

_counters: dict[str, int] = defaultdict(int)
_start_time = time.time()


def inc(name: str, amount: int = 1) -> None:
    _counters[name] += amount


async def metrics_endpoint(request: Request) -> PlainTextResponse:
    try:
        from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, CollectorRegistry, Gauge, Counter
        registry = CollectorRegistry()
        up = Gauge("vela_up", "Vela server is up", registry=registry)
        up.set(1)
        uptime = Gauge("vela_uptime_seconds", "Server uptime", registry=registry)
        uptime.set(time.time() - _start_time)
        for name, value in _counters.items():
            c = Counter(f"vela_{name}_total", f"Counter for {name}", registry=registry)
            c.inc(value)
        return PlainTextResponse(generate_latest(registry).decode(), media_type=CONTENT_TYPE_LATEST)
    except ImportError:
        pass

    lines = [
        "# HELP vela_up Vela server is up",
        "# TYPE vela_up gauge",
        "vela_up 1",
        "# HELP vela_uptime_seconds Server uptime in seconds",
        "# TYPE vela_uptime_seconds gauge",
        f"vela_uptime_seconds {time.time() - _start_time:.1f}",
    ]
    for name, value in sorted(_counters.items()):
        lines.append(f"# HELP vela_{name}_total Counter for {name}")
        lines.append(f"# TYPE vela_{name}_total counter")
        lines.append(f"vela_{name}_total {value}")

    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")
