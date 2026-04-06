"""Tests for the DAG engine — IR parsing, safe_eval, executor."""

import pytest
import asyncio
from app.core.dag_engine.ir import parse_workflow_ir, WorkflowIR, NodeDef, EdgeDef
from app.core.dag_engine.executor import DAGExecutor, _safe_eval


# ---------------------------------------------------------------------------
# _safe_eval
# ---------------------------------------------------------------------------

class TestSafeEval:
    def test_simple_comparison(self):
        assert _safe_eval("x == 1", {"x": 1}) is True
        assert _safe_eval("x == 2", {"x": 1}) is False

    def test_string_comparison(self):
        assert _safe_eval("intent != 'chitchat'", {"intent": "data_query"}) is True
        assert _safe_eval("intent != 'chitchat'", {"intent": "chitchat"}) is False

    def test_boolean_operators(self):
        assert _safe_eval("a > 0 and b > 0", {"a": 1, "b": 2}) is True
        assert _safe_eval("a > 0 and b > 0", {"a": 1, "b": -1}) is False
        assert _safe_eval("a > 0 or b > 0", {"a": -1, "b": 2}) is True

    def test_not_operator(self):
        assert _safe_eval("not x", {"x": False}) is True
        assert _safe_eval("not x", {"x": True}) is False

    def test_numeric_comparisons(self):
        assert _safe_eval("score >= 0.8", {"score": 0.9}) is True
        assert _safe_eval("score >= 0.8", {"score": 0.5}) is False
        assert _safe_eval("count < 100", {"count": 50}) is True

    def test_in_operator(self):
        assert _safe_eval("x in [1, 2, 3]", {"x": 2}) is True
        assert _safe_eval("x in [1, 2, 3]", {"x": 5}) is False

    def test_unknown_variable_raises(self):
        with pytest.raises(ValueError, match="Unknown variable"):
            _safe_eval("y == 1", {"x": 1})

    def test_invalid_syntax_raises(self):
        with pytest.raises(ValueError, match="Invalid expression"):
            _safe_eval("x ===== 1", {"x": 1})

    def test_dangerous_expressions_blocked(self):
        with pytest.raises(ValueError):
            _safe_eval("__import__('os').system('ls')", {})

    def test_attribute_access_blocked(self):
        with pytest.raises(ValueError):
            _safe_eval("x.__class__", {"x": 1})

    def test_call_expression_blocked(self):
        with pytest.raises(ValueError):
            _safe_eval("len(x)", {"x": [1, 2]})

    def test_constant_values(self):
        assert _safe_eval("1 == 1", {}) is True
        assert _safe_eval("'hello' == 'hello'", {}) is True

    def test_chained_comparison(self):
        assert _safe_eval("1 < x < 10", {"x": 5}) is True
        assert _safe_eval("1 < x < 10", {"x": 15}) is False


# ---------------------------------------------------------------------------
# parse_workflow_ir
# ---------------------------------------------------------------------------

class TestParseWorkflowIR:
    def test_basic_parsing(self):
        raw = {
            "workflow_id": "w1",
            "name": "Test",
            "version": 1,
            "global_variables": {"model": "deepseek"},
            "nodes": [
                {"id": "n1", "type": "llm_call", "config": {"template": "hi"}, "inputs": {}, "outputs": ["result"]},
                {"id": "n2", "type": "sql_exec", "config": {}, "inputs": {"sql": "$n1.result"}, "outputs": []},
            ],
            "edges": [
                {"from": "n1", "to": "n2", "condition": None},
            ],
        }
        wf = parse_workflow_ir(raw)
        assert wf.workflow_id == "w1"
        assert len(wf.nodes) == 2
        assert len(wf.edges) == 1
        assert wf.nodes[0].id == "n1"
        assert wf.edges[0].from_node == "n1"
        assert wf.edges[0].to_node == "n2"

    def test_defaults(self):
        raw = {}
        wf = parse_workflow_ir(raw)
        assert wf.workflow_id == ""
        assert wf.version == 1
        assert wf.nodes == []
        assert wf.edges == []

    def test_edge_with_condition(self):
        raw = {
            "nodes": [{"id": "a", "type": "t"}, {"id": "b", "type": "t"}],
            "edges": [{"from": "a", "to": "b", "condition": "intent == 'data_query'"}],
        }
        wf = parse_workflow_ir(raw)
        assert wf.edges[0].condition == "intent == 'data_query'"


# ---------------------------------------------------------------------------
# DAGExecutor
# ---------------------------------------------------------------------------

class TestDAGExecutor:
    @staticmethod
    def _make_workflow(nodes, edges, global_vars=None):
        return WorkflowIR(
            workflow_id="test",
            name="test",
            version=1,
            global_variables=global_vars or {},
            nodes=nodes,
            edges=edges,
        )

    @pytest.mark.asyncio
    async def test_linear_execution(self):
        nodes = [
            NodeDef(id="a", type="mock", config={}, inputs={}),
            NodeDef(id="b", type="mock", config={}, inputs={"prev": "$a.value"}),
        ]
        edges = [EdgeDef(from_node="a", to_node="b")]
        wf = self._make_workflow(nodes, edges)

        executor = DAGExecutor(wf)
        call_order = []

        async def mock_handler(config, inputs, context):
            call_order.append("called")
            return {"value": len(call_order)}

        executor.register_handler("mock", mock_handler)
        results = await executor.execute()

        assert results["a"]["value"] == 1
        assert results["b"]["value"] == 2

    @pytest.mark.asyncio
    async def test_edge_condition_skips_node(self):
        nodes = [
            NodeDef(id="a", type="mock", config={}, inputs={}),
            NodeDef(id="b", type="mock", config={}, inputs={}),
        ]
        edges = [EdgeDef(from_node="a", to_node="b", condition="intent == 'data_query'")]
        wf = self._make_workflow(nodes, edges)

        executor = DAGExecutor(wf)

        async def handler_a(config, inputs, context):
            return {"intent": "chitchat"}

        async def handler_b(config, inputs, context):
            return {"reached": True}

        executor.register_handler("mock", handler_a)

        results = await executor.execute()
        assert "b" not in results

    @pytest.mark.asyncio
    async def test_cycle_detection(self):
        nodes = [
            NodeDef(id="a", type="mock"),
            NodeDef(id="b", type="mock"),
        ]
        edges = [
            EdgeDef(from_node="a", to_node="b"),
            EdgeDef(from_node="b", to_node="a"),
        ]
        wf = self._make_workflow(nodes, edges)
        executor = DAGExecutor(wf)
        executor.register_handler("mock", lambda c, i, ctx: {})

        with pytest.raises(ValueError, match="Cycle detected"):
            await executor.execute()

    @pytest.mark.asyncio
    async def test_global_variable_resolution(self):
        nodes = [
            NodeDef(id="a", type="mock", config={}, inputs={"model": "$global.model"}),
        ]
        wf = self._make_workflow(nodes, [], global_vars={"model": "deepseek"})
        executor = DAGExecutor(wf)

        captured = {}

        async def handler(config, inputs, context):
            captured.update(inputs)
            return {}

        executor.register_handler("mock", handler)
        await executor.execute()

        assert captured["model"] == "deepseek"

    @pytest.mark.asyncio
    async def test_node_failure_captured(self):
        nodes = [NodeDef(id="a", type="mock")]
        wf = self._make_workflow(nodes, [])
        executor = DAGExecutor(wf)

        async def failing_handler(config, inputs, context):
            raise RuntimeError("boom")

        executor.register_handler("mock", failing_handler)
        results = await executor.execute()

        assert "error" in results["a"]
        assert "boom" in results["a"]["error"]

    @pytest.mark.asyncio
    async def test_streaming_includes_edge_conditions(self):
        nodes = [
            NodeDef(id="a", type="mock"),
            NodeDef(id="b", type="mock"),
        ]
        edges = [EdgeDef(from_node="a", to_node="b", condition="skip == True")]
        wf = self._make_workflow(nodes, edges)
        executor = DAGExecutor(wf)

        async def handler(config, inputs, context):
            return {"skip": False}

        executor.register_handler("mock", handler)

        events = []
        async for ev in executor.execute_streaming():
            events.append(ev)

        skip_events = [e for e in events if e.get("event") == "node_skip" and e.get("node_id") == "b"]
        assert len(skip_events) == 1

    @pytest.mark.asyncio
    async def test_no_handler_skips_node(self):
        nodes = [NodeDef(id="a", type="unknown_type")]
        wf = self._make_workflow(nodes, [])
        executor = DAGExecutor(wf)

        results = await executor.execute()
        assert "a" not in results
