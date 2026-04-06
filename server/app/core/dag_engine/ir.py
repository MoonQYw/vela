"""Parse Workflow IR JSON into a DAG structure for execution."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class NodeDef:
    id: str
    type: str
    config: dict = field(default_factory=dict)
    inputs: dict[str, str] = field(default_factory=dict)
    outputs: list[str] = field(default_factory=list)


@dataclass
class EdgeDef:
    from_node: str
    to_node: str
    condition: str | None = None


@dataclass
class WorkflowIR:
    workflow_id: str
    name: str
    version: int
    global_variables: dict = field(default_factory=dict)
    nodes: list[NodeDef] = field(default_factory=list)
    edges: list[EdgeDef] = field(default_factory=list)


def parse_workflow_ir(raw: dict) -> WorkflowIR:
    nodes = [
        NodeDef(
            id=n["id"],
            type=n["type"],
            config=n.get("config", {}),
            inputs=n.get("inputs", {}),
            outputs=n.get("outputs", []),
        )
        for n in raw.get("nodes", [])
    ]

    edges = [
        EdgeDef(
            from_node=e["from"],
            to_node=e["to"],
            condition=e.get("condition"),
        )
        for e in raw.get("edges", [])
    ]

    return WorkflowIR(
        workflow_id=raw.get("workflow_id", ""),
        name=raw.get("name", ""),
        version=raw.get("version", 1),
        global_variables=raw.get("global_variables", {}),
        nodes=nodes,
        edges=edges,
    )
