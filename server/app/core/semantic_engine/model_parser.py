"""Parse and validate semantic model JSON structure."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ColumnDef:
    name: str
    type: str
    description: str = ""
    is_primary_key: bool = False
    enum_values: list[str] = field(default_factory=list)


@dataclass
class CalculatedFieldDef:
    name: str
    expression: str
    type: str = ""
    description: str = ""


@dataclass
class ModelDef:
    name: str
    source_table: str
    description: str = ""
    columns: list[ColumnDef] = field(default_factory=list)
    calculated_fields: list[CalculatedFieldDef] = field(default_factory=list)


@dataclass
class MetricDef:
    name: str
    display_name: str
    expression: str
    type: str = "decimal"
    filters: list[str] = field(default_factory=list)
    time_grain: str = ""
    synonyms: list[str] = field(default_factory=list)


@dataclass
class RelationshipDef:
    name: str
    from_model: str
    from_column: str
    to_model: str
    to_column: str
    type: str = "many_to_one"
    join_type: str = "LEFT JOIN"


@dataclass
class DimensionHierarchy:
    name: str
    levels: list[str]
    source_column: str


@dataclass
class ParsedSemanticModel:
    models: list[ModelDef] = field(default_factory=list)
    metrics: list[MetricDef] = field(default_factory=list)
    relationships: list[RelationshipDef] = field(default_factory=list)
    hierarchies: list[DimensionHierarchy] = field(default_factory=list)


def parse_semantic_model(raw: dict) -> ParsedSemanticModel:
    models = []
    for m in raw.get("models", []):
        cols = [
            ColumnDef(
                name=c["name"],
                type=c.get("type", "string"),
                description=c.get("description", ""),
                is_primary_key=c.get("is_primary_key", False),
                enum_values=c.get("enum_values", []),
            )
            for c in m.get("columns", [])
        ]
        calcs = [
            CalculatedFieldDef(
                name=cf["name"],
                expression=cf["expression"],
                type=cf.get("type", ""),
                description=cf.get("description", ""),
            )
            for cf in m.get("calculated_fields", [])
        ]
        models.append(
            ModelDef(
                name=m["name"],
                source_table=m.get("source_table", m["name"]),
                description=m.get("description", ""),
                columns=cols,
                calculated_fields=calcs,
            )
        )

    metrics = [
        MetricDef(
            name=mt["name"],
            display_name=mt.get("display_name", mt["name"]),
            expression=mt["expression"],
            type=mt.get("type", "decimal"),
            filters=mt.get("filters", []),
            time_grain=mt.get("time_grain", ""),
            synonyms=mt.get("synonyms", []),
        )
        for mt in raw.get("metrics", [])
    ]

    relationships = [
        RelationshipDef(
            name=r.get("name", ""),
            from_model=r["from"]["model"] if isinstance(r["from"], dict) else r["from_model"],
            from_column=r["from"]["column"] if isinstance(r["from"], dict) else r["from_column"],
            to_model=r["to"]["model"] if isinstance(r["to"], dict) else r["to_model"],
            to_column=r["to"]["column"] if isinstance(r["to"], dict) else r["to_column"],
            type=r.get("type", "many_to_one"),
            join_type=r.get("join_type", "LEFT JOIN"),
        )
        for r in raw.get("relationships", [])
    ]

    hierarchies = [
        DimensionHierarchy(
            name=h["name"],
            levels=h["levels"],
            source_column=h["source_column"],
        )
        for h in raw.get("dimension_hierarchies", [])
    ]

    return ParsedSemanticModel(
        models=models, metrics=metrics, relationships=relationships, hierarchies=hierarchies
    )
