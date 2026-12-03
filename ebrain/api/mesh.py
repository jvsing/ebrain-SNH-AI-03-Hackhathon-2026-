"""The 3D Memory Mesh payload: only stored records of the caller, and only stored relations."""

from dataclasses import dataclass, field
from uuid import UUID

from ebrain.contracts.engine import MemoryAt
from ebrain.contracts.graph import (
    GROUPING_EDGES,
    ClusterBasis,
    EdgeKind,
    GraphCluster,
    GraphEdge,
    GraphNode,
    GraphPayload,
    NodeKind,
)
from ebrain.contracts.vocabulary import AgentKind, ClaimStatus, SupportRole
from ebrain.engine import normalize

from .present import Records, Support, in_project


@dataclass
class _Builder:
    limit: int
    nodes: dict[str, GraphNode] = field(default_factory=dict)
    edges: dict[tuple[str, str, EdgeKind], dict[UUID, None]] = field(default_factory=dict)
    projects: dict[str, str] = field(default_factory=dict)
    truncated: bool = False

    def cluster(self, project: str) -> str:
        key = f"project:{normalize.name(project)}"
        self.projects.setdefault(key, project)
        return key

    def room(self, *ids: str) -> bool:
        fits = len(self.nodes) + sum(i not in self.nodes for i in ids) <= self.limit
        self.truncated |= not fits
        return fits

    def edge(self, source: str, target: str, kind: EdgeKind, *evidence: UUID) -> None:
        self.edges.setdefault((source, target, kind), {}).update(dict.fromkeys(evidence))

    def memory(self, memory: MemoryAt) -> bool:
        claim = memory.claim
        subject = f"subject:{normalize.name(claim.project)}/{claim.subject_norm}"
        node = f"memory:{claim.id}"
        if not self.room(subject, node):
            return False
        cluster = self.cluster(claim.project)
        self.nodes.setdefault(
            subject, GraphNode(id=subject, kind=NodeKind.SUBJECT, label=claim.subject_label, cluster_id=cluster)
        )
        self.nodes[node] = GraphNode(
            id=node,
            kind=NodeKind.MEMORY,
            label=f"{claim.predicate}: {claim.value}",
            detail=", ".join(f"{k}={val}" for k, val in claim.scope) or None,
            status=memory.status,
            confidence=memory.confidence,
            stale=memory.stale,
            cluster_id=cluster,
            memory_id=claim.id,
            open_path=f"/?memory={claim.id}",
        )
        self.edge(node, subject, EdgeKind.ABOUT)
        return True

    def evidence(self, claim_id: UUID, item: Support) -> None:
        evidence, session = f"evidence:{item.evidence.id}", f"session:{item.session.id}"
        if not self.room(evidence, session):
            return
        cluster = self.cluster(item.session.project)
        self.nodes.setdefault(
            session,
            GraphNode(
                id=session,
                kind=NodeKind.SESSION,
                label=item.session.title or f"{item.session.agent_kind.value} session",
                cluster_id=cluster,
                session_id=item.session.id,
            ),
        )
        self.nodes.setdefault(
            evidence,
            GraphNode(
                id=evidence,
                kind=NodeKind.EVIDENCE,
                label=item.evidence.source_label,
                detail=item.evidence.source_kind.value,
                cluster_id=cluster,
                session_id=item.session.id,
                open_path=f"/?memory={claim_id}",
            ),
        )
        kind = EdgeKind.SUPPORTED_BY if item.record.role is SupportRole.SUPPORTS else EdgeKind.OPPOSED_BY
        self.edge(f"memory:{claim_id}", evidence, kind, item.evidence.id)
        self.edge(evidence, session, EdgeKind.FROM_SESSION)


def build(records: Records, project: str | None, include_evidence: bool, limit: int) -> GraphPayload:
    memories = sorted(
        (m for m in records.current.values() if in_project(m.claim.project, project)),
        key=lambda m: (m.status is ClaimStatus.ACCEPTED, m.version.known_from, str(m.claim.id)),
        reverse=True,
    )
    graph = _Builder(limit)
    shown = [m.claim.id for m in memories if graph.memory(m)]
    supports = {claim_id: records.supports_now(claim_id) for claim_id in shown}
    if include_evidence:
        for claim_id, found in supports.items():
            for item in found:
                graph.evidence(claim_id, item)

    for relation in records.state.relations:
        assertion = records.assertions.get(relation.assertion_id)
        # A relation to a forgotten or omitted memory is not drawn, and neither is one without a backing record.
        if (
            relation.ended_seq is None
            and relation.from_claim_id in supports
            and relation.to_claim_id in supports
            and assertion is not None
            and assertion.evidence_id in records.evidence
        ):
            graph.edge(
                f"memory:{relation.from_claim_id}",
                f"memory:{relation.to_claim_id}",
                EdgeKind(relation.type.value),
                assertion.evidence_id,
            )

    sizes: dict[str, int] = {}
    for node in graph.nodes.values():
        if node.cluster_id:
            sizes[node.cluster_id] = sizes.get(node.cluster_id, 0) + 1
    agents = {s.session.agent_kind for found in supports.values() for s in found}
    return GraphPayload(
        revision=records.state.revision,
        generated_at=records.now,
        nodes=list(graph.nodes.values()),
        edges=[
            GraphEdge(
                id=f"{kind.value}:{source}>{target}",
                source=source,
                target=target,
                kind=kind,
                grouping=kind in GROUPING_EDGES,
                evidence_ids=list(evidence),
            )
            for (source, target, kind), evidence in graph.edges.items()
        ],
        clusters=[
            GraphCluster(id=key, label=name, basis=ClusterBasis.PROJECT, size=sizes[key])
            for key, name in graph.projects.items()
            if key in sizes
        ],
        truncated=graph.truncated,
        synthetic=agents == {AgentKind.DEMO},  # only when every record behind the picture is demonstration data
    )
