"""DAG Executor — topological sort with parallel execution, checkpoint support."""

from __future__ import annotations

import asyncio
import ast
import operator
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from typing import Any

from loguru import logger

from app.core.dag_engine.ir import WorkflowIR, NodeDef, EdgeDef
from app.core.dag_engine.checkpoint import CheckpointManager

_SAFE_OPS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne,
    ast.Lt: operator.lt, ast.LtE: operator.le,
    ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.And: lambda a, b: a and b,
    ast.Or: lambda a, b: a or b,
    ast.Not: operator.not_,
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b,
}


def _safe_eval(expr: str, variables: dict[str, Any]) -> Any:
    """Evaluate a simple comparison expression without using eval()."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise ValueError(f"Invalid expression: {expr}")

    def _eval_node(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in variables:
                return variables[node.id]
            raise ValueError(f"Unknown variable: {node.id}")
        if isinstance(node, ast.Compare):
            left = _eval_node(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                fn = _SAFE_OPS.get(type(op))
                if fn is None:
                    raise ValueError(f"Unsupported operator: {type(op).__name__}")
                right = _eval_node(comparator)
                if not fn(left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.BoolOp):
            fn = _SAFE_OPS[type(node.op)]
            values = [_eval_node(v) for v in node.values]
            result = values[0]
            for v in values[1:]:
                result = fn(result, v)
            return result
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not _eval_node(node.operand)
        if isinstance(node, (ast.List, ast.Tuple)):
            return [_eval_node(e) for e in node.elts]
        if isinstance(node, ast.Str):
            return node.s
        if isinstance(node, ast.Num):
            return node.n
        raise ValueError(f"Unsupported expression node: {type(node).__name__}")

    return _eval_node(tree)


class DAGExecutor:
    def __init__(
        self,
        workflow: WorkflowIR,
        context: dict[str, Any] | None = None,
        checkpoint: CheckpointManager | None = None,
        run_id: str | None = None,
    ):
        self._workflow = workflow
        self._context: dict[str, Any] = {
            "global": workflow.global_variables,
            **(context or {}),
        }
        self._node_map: dict[str, NodeDef] = {n.id: n for n in workflow.nodes}
        self._results: dict[str, dict[str, Any]] = {}
        self._node_handlers: dict[str, Any] = {}
        self._checkpoint = checkpoint
        self._run_id = run_id or "default"

    def register_handler(self, node_type: str, handler: Any) -> None:
        self._node_handlers[node_type] = handler

    def _build_graph(self) -> tuple[dict[str, int], dict[str, list[str]], dict[str, list[EdgeDef]]]:
        """Build in-degree map, adjacency list, and incoming edges map."""
        in_degree: dict[str, int] = defaultdict(int)
        adj: dict[str, list[str]] = defaultdict(list)
        incoming: dict[str, list[EdgeDef]] = defaultdict(list)

        for node in self._workflow.nodes:
            in_degree.setdefault(node.id, 0)

        for edge in self._workflow.edges:
            adj[edge.from_node].append(edge.to_node)
            in_degree[edge.to_node] += 1
            incoming[edge.to_node].append(edge)

        return in_degree, adj, incoming

    def _topo_sort(self) -> list[str]:
        in_degree, adj, _ = self._build_graph()
        queue = deque(nid for nid, deg in in_degree.items() if deg == 0)
        order = []
        while queue:
            nid = queue.popleft()
            order.append(nid)
            for neighbor in adj[nid]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(order) != len(self._node_map):
            missing = set(self._node_map) - set(order)
            raise ValueError(f"Cycle detected in DAG involving nodes: {missing}")

        return order

    def _topo_layers(self) -> list[list[str]]:
        """Group nodes into layers for parallel execution.

        Nodes in the same layer have no dependencies on each other.
        """
        in_degree, adj, _ = self._build_graph()
        layers: list[list[str]] = []
        queue = [nid for nid, deg in in_degree.items() if deg == 0]

        while queue:
            layers.append(queue)
            next_queue = []
            for nid in queue:
                for neighbor in adj[nid]:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        next_queue.append(neighbor)
            queue = next_queue

        total = sum(len(layer) for layer in layers)
        if total != len(self._node_map):
            raise ValueError("Cycle detected in DAG")

        return layers

    def _resolve_ref(self, ref: str) -> Any:
        """Resolve a variable reference like $node_id.output_key or $global.key."""
        if not ref.startswith("$"):
            return ref
        ref = ref[1:]
        parts = ref.split(".", 1)
        if len(parts) == 2:
            scope, key = parts
            if scope == "global":
                return self._context.get("global", {}).get(key)
            return self._results.get(scope, {}).get(key)
        return self._context.get(ref)

    def _resolve_inputs(self, node: NodeDef) -> dict[str, Any]:
        return {k: self._resolve_ref(v) for k, v in node.inputs.items()}

    def _check_edge_condition(self, edge: EdgeDef) -> bool:
        if not edge.condition:
            return True
        try:
            variables = dict(self._results.get(edge.from_node, {}))
            return bool(_safe_eval(edge.condition, variables))
        except Exception:
            return True

    async def _execute_node(self, node_id: str, incoming: dict[str, list[EdgeDef]]) -> dict[str, Any] | None:
        """Execute a single node, return result or None if skipped."""
        node = self._node_map.get(node_id)
        if not node:
            return None

        # Check incoming edge conditions
        node_incoming = incoming.get(node_id, [])
        if node_incoming and not all(self._check_edge_condition(e) for e in node_incoming):
            logger.info(f"Skipping node {node_id}: edge condition not met")
            return None

        # Try loading from checkpoint
        if self._checkpoint:
            cached = await self._checkpoint.load(self._workflow.workflow_id, self._run_id, node_id)
            if cached is not None:
                logger.info(f"Loaded node {node_id} from checkpoint")
                self._results[node_id] = cached
                return cached

        handler = self._node_handlers.get(node.type)
        if not handler:
            logger.warning(f"No handler for node type '{node.type}', skipping {node_id}")
            return None

        inputs = self._resolve_inputs(node)
        logger.info(f"Executing node: {node_id} (type={node.type})")

        try:
            result = await handler(node.config, inputs, self._context)
            self._results[node_id] = result or {}

            if self._checkpoint:
                await self._checkpoint.save(
                    self._workflow.workflow_id, self._run_id, node_id, result or {}
                )

            return result
        except Exception as e:
            logger.error(f"Node {node_id} failed: {e}")
            self._results[node_id] = {"error": str(e)}
            return {"error": str(e)}

    async def execute(self) -> dict[str, Any]:
        """Execute all nodes with parallel execution of independent nodes."""
        layers = self._topo_layers()
        _, _, incoming = self._build_graph()

        for layer in layers:
            if len(layer) == 1:
                await self._execute_node(layer[0], incoming)
            else:
                tasks = [self._execute_node(nid, incoming) for nid in layer]
                await asyncio.gather(*tasks)

        return self._results

    async def execute_streaming(self) -> AsyncIterator[dict]:
        """Execute and yield progress updates for SSE streaming."""
        layers = self._topo_layers()
        _, _, incoming = self._build_graph()

        for layer in layers:
            if len(layer) == 1:
                node_id = layer[0]
                node = self._node_map.get(node_id)
                if not node:
                    continue

                node_incoming = incoming.get(node_id, [])
                if node_incoming and not all(self._check_edge_condition(e) for e in node_incoming):
                    yield {"event": "node_skip", "node_id": node_id, "reason": "edge condition not met"}
                    continue

                yield {"event": "node_start", "node_id": node_id, "type": node.type}
                result = await self._execute_node(node_id, incoming)
                if result and "error" in result:
                    yield {"event": "node_error", "node_id": node_id, "error": result["error"]}
                else:
                    yield {"event": "node_complete", "node_id": node_id, "result": result}
            else:
                # Parallel execution of layer
                for nid in layer:
                    node = self._node_map.get(nid)
                    if node:
                        yield {"event": "node_start", "node_id": nid, "type": node.type}

                tasks = [self._execute_node(nid, incoming) for nid in layer]
                results = await asyncio.gather(*tasks)

                for nid, result in zip(layer, results):
                    if result and "error" in result:
                        yield {"event": "node_error", "node_id": nid, "error": result["error"]}
                    elif result is None:
                        yield {"event": "node_skip", "node_id": nid, "reason": "skipped"}
                    else:
                        yield {"event": "node_complete", "node_id": nid, "result": result}
