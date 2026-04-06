"""Tests for workflow IR parsing."""

import pytest
from app.core.dag_engine.ir import parse_workflow_ir, NodeDef, EdgeDef, WorkflowIR


class TestWorkflowIR:
    def test_full_workflow(self):
        raw = {
            "workflow_id": "wf-001",
            "name": "NL2SQL Pipeline",
            "version": 2,
            "global_variables": {"model": "deepseek", "timeout": 30},
            "nodes": [
                {
                    "id": "intent",
                    "type": "llm_call",
                    "config": {"template": "classify intent"},
                    "inputs": {"query": "$global.user_query"},
                    "outputs": ["intent_type"],
                },
                {
                    "id": "sql_gen",
                    "type": "llm_call",
                    "config": {"template": "generate sql"},
                    "inputs": {"intent": "$intent.intent_type"},
                    "outputs": ["sql"],
                },
                {
                    "id": "exec",
                    "type": "sql_exec",
                    "config": {"timeout": 30},
                    "inputs": {"sql": "$sql_gen.sql"},
                    "outputs": ["data"],
                },
            ],
            "edges": [
                {"from": "intent", "to": "sql_gen", "condition": "intent_type != 'chitchat'"},
                {"from": "sql_gen", "to": "exec"},
            ],
        }

        wf = parse_workflow_ir(raw)

        assert wf.workflow_id == "wf-001"
        assert wf.name == "NL2SQL Pipeline"
        assert wf.version == 2
        assert wf.global_variables["model"] == "deepseek"
        assert len(wf.nodes) == 3
        assert len(wf.edges) == 2

        assert wf.nodes[0].type == "llm_call"
        assert wf.nodes[2].type == "sql_exec"
        assert wf.edges[0].condition == "intent_type != 'chitchat'"
        assert wf.edges[1].condition is None

    def test_minimal_node(self):
        raw = {"nodes": [{"id": "n1", "type": "noop"}]}
        wf = parse_workflow_ir(raw)
        assert wf.nodes[0].config == {}
        assert wf.nodes[0].inputs == {}
        assert wf.nodes[0].outputs == []

    def test_empty_input(self):
        wf = parse_workflow_ir({})
        assert isinstance(wf, WorkflowIR)
        assert wf.nodes == []
        assert wf.edges == []

    def test_node_dataclass(self):
        n = NodeDef(id="x", type="t", config={"a": 1}, inputs={"b": "$c.d"}, outputs=["e"])
        assert n.id == "x"
        assert n.config["a"] == 1

    def test_edge_dataclass(self):
        e = EdgeDef(from_node="a", to_node="b", condition="x > 1")
        assert e.from_node == "a"
        assert e.condition == "x > 1"

    def test_edge_no_condition(self):
        e = EdgeDef(from_node="a", to_node="b")
        assert e.condition is None
