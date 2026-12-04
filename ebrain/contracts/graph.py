"""Payload of the 3D Memory Mesh (SCR-024; Page 09 §§3-5, 7).

Every node and edge comes from stored records of the caller. Grouping edges and real relations are
distinct (Page 09 §4). The client may highlight and filter; it never invents.
"""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .vocabulary import ClaimStatus, Confidence


class GraphModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NodeKind(StrEnum):
    SUBJECT = "SUBJECT"
    MEMORY = "MEMORY"
    EVIDENCE = "EVIDENCE"
    SESSION = "SESSION"


class EdgeKind(StrEnum):
    ABOUT = "ABOUT"  # memory -> subject (grouping)
    FROM_SESSION = "FROM_SESSION"  # evidence -> session (grouping)
    SUPPORTED_BY = "SUPPORTED_BY"  # memory -> evidence
    OPPOSED_BY = "OPPOSED_BY"
    SUPERSEDES = "SUPERSEDES"
    REFINES = "REFINES"
    CONTRADICTS = "CONTRADICTS"
    DEPENDS_ON = "DEPENDS_ON"
    RELATED = "RELATED"


GROUPING_EDGES = frozenset({EdgeKind.ABOUT, EdgeKind.FROM_SESSION})


class ClusterBasis(StrEnum):
    PROJECT = "PROJECT"
    SUBJECT = "SUBJECT"
    RELATIONS = "RELATIONS"  # connected component of stored relations (stretch P1)
    UNCLASSIFIED = "UNCLASSIFIED"
    SOURCE = "SOURCE"  # one contributing source of sessions
    SHARED = "SHARED"  # supported by more than one source
    COLLECTION = "COLLECTION"  # a project or a note inside a source cluster


class GraphNode(GraphModel):
    id: str = Field(description="Stable across refreshes: '<kind>:<uuid or key>'.")
    kind: NodeKind
    label: str
    detail: str | None = None
    status: ClaimStatus | None = None
    confidence: Confidence | None = None
    stale: bool = False
    cluster_id: str | None = None
    memory_id: UUID | None = None
    session_id: UUID | None = None
    open_path: str | None = Field(default=None, description="Web path of the evidence or detail view.")
    subject: str | None = None
    project: str | None = None
    sources: list[str] = Field(default_factory=list, description="Ids of the top clusters that contributed.")
    synthetic: bool = Field(default=False, description="True when only demonstration records stand behind it.")


class GraphEdge(GraphModel):
    id: str
    source: str
    target: str
    kind: EdgeKind
    grouping: bool
    evidence_ids: list[UUID] = Field(default_factory=list, description="Records that back a real relation.")


class GraphCluster(GraphModel):
    id: str
    label: str
    basis: ClusterBasis
    size: int = Field(ge=0, description="Nodes of this payload inside the cluster.")
    parent_id: str | None = None
    total: int | None = Field(default=None, description="Memories that belong here, including omitted ones.")


class GraphPayload(GraphModel):
    revision: int
    generated_at: datetime
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    clusters: list[GraphCluster]
    truncated: bool = False
    omitted_memories: int = Field(default=0, ge=0)
    synthetic: bool = Field(default=False, description="True only for the labelled demonstration dataset.")

    @model_validator(mode="after")
    def _consistent(self) -> "GraphPayload":
        nodes = {n.id for n in self.nodes}
        if len(nodes) != len(self.nodes):
            raise ValueError("duplicate node id")
        clusters = {c.id for c in self.clusters}
        top = {c.id for c in self.clusters if c.parent_id is None}
        for cluster in self.clusters:
            if cluster.parent_id is not None and cluster.parent_id not in top:
                raise ValueError(f"cluster {cluster.id} names a parent that is not a top cluster")
        for edge in self.edges:
            if edge.source not in nodes or edge.target not in nodes:
                raise ValueError(f"edge {edge.id} points outside the payload")
            if edge.grouping != (edge.kind in GROUPING_EDGES):
                raise ValueError(f"edge {edge.id} mixes grouping and real relation")
            if not edge.grouping and not edge.evidence_ids:
                raise ValueError(f"relation edge {edge.id} has no backing record")
        for node in self.nodes:
            if node.cluster_id is not None and node.cluster_id not in clusters:
                raise ValueError(f"node {node.id} names a missing cluster")
            if not top.issuperset(node.sources):
                raise ValueError(f"node {node.id} names a source that is not a top cluster")
        return self
