"""The 3D Memory Mesh payload: only stored records of the caller, and only stored relations."""

import hashlib
import re
from collections import Counter
from collections.abc import Container, Sequence
from dataclasses import dataclass, field
from datetime import UTC
from uuid import UUID

from ebrain.contracts.engine import ClaimRecord, MemoryAt, SessionRecord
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

    def session_place(self, session: SessionRecord) -> tuple[str, list[str]]:
        """The cluster of a session and of its evidence, and the sources named on those nodes."""
        return self.cluster(session.project), []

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
        self.nodes[node] = _memory_node(memory, cluster)
        self.edge(node, subject, EdgeKind.ABOUT)
        return True

    def evidence(self, claim_id: UUID, item: Support) -> None:
        evidence, session = f"evidence:{item.evidence.id}", f"session:{item.session.id}"
        if not self.room(evidence, session):
            return
        cluster, sources = self.session_place(item.session)
        self.nodes.setdefault(
            session,
            GraphNode(
                id=session,
                kind=NodeKind.SESSION,
                label=item.session.title or f"{item.session.agent_kind.value} session",
                cluster_id=cluster,
                sources=sources,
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
                sources=sources,
                session_id=item.session.id,
                open_path=f"/?memory={claim_id}",
            ),
        )
        kind = EdgeKind.SUPPORTED_BY if item.record.role is SupportRole.SUPPORTS else EdgeKind.OPPOSED_BY
        self.edge(f"memory:{claim_id}", evidence, kind, item.evidence.id)
        self.edge(evidence, session, EdgeKind.FROM_SESSION)


def _memory_node(memory: MemoryAt, cluster_id: str) -> GraphNode:
    claim = memory.claim
    return GraphNode(
        id=f"memory:{claim.id}",
        kind=NodeKind.MEMORY,
        label=f"{claim.predicate}: {claim.value}",
        detail=", ".join(f"{k}={val}" for k, val in claim.scope) or None,
        status=memory.status,
        confidence=memory.confidence,
        stale=memory.stale,
        cluster_id=cluster_id,
        memory_id=claim.id,
        open_path=f"/?memory={claim.id}",
    )


def _eligible(records: Records, project: str | None, pins: Sequence[UUID]) -> list[MemoryAt]:
    """The memories this view may show, in the order they get room: pinned ones first, as listed.

    A pin only reorders: one that names no eligible memory (unknown, foreign, forgotten) has no effect.
    """
    memories = sorted(
        (m for m in records.current.values() if in_project(m.claim.project, project)),
        key=lambda m: (m.status is ClaimStatus.ACCEPTED, m.version.known_from, str(m.claim.id)),
        reverse=True,
    )
    rank = {pin: position for position, pin in enumerate(dict.fromkeys(pins))}
    return sorted(memories, key=lambda m: rank.get(m.claim.id, len(rank)))  # stable: the rest keep their order


def _relations(graph: _Builder, records: Records, shown: Container[UUID]) -> None:
    for relation in records.state.relations:
        assertion = records.assertions.get(relation.assertion_id)
        # A relation to a forgotten or omitted memory is not drawn, and neither is one without a backing record.
        if (
            relation.ended_seq is None
            and relation.from_claim_id in shown
            and relation.to_claim_id in shown
            and assertion is not None
            and assertion.evidence_id in records.evidence
        ):
            graph.edge(
                f"memory:{relation.from_claim_id}",
                f"memory:{relation.to_claim_id}",
                EdgeKind(relation.type.value),
                assertion.evidence_id,
            )


def _edges(graph: _Builder) -> list[GraphEdge]:
    return [
        GraphEdge(
            id=f"{kind.value}:{source}>{target}",
            source=source,
            target=target,
            kind=kind,
            grouping=kind in GROUPING_EDGES,
            evidence_ids=list(evidence),
        )
        for (source, target, kind), evidence in graph.edges.items()
    ]


def _demonstration_only(shown: dict[UUID, list[Support]]) -> bool:
    """True only when every record behind the picture is demonstration data."""
    return {s.session.agent_kind for found in shown.values() for s in found} == {AgentKind.DEMO}


def build(
    records: Records, project: str | None, include_evidence: bool, limit: int, pins: Sequence[UUID] = ()
) -> GraphPayload:
    """Grouped by project, around subject nodes."""
    graph = _Builder(limit)
    shown = [m.claim.id for m in _eligible(records, project, pins) if graph.memory(m)]
    supports = {claim_id: records.supports_now(claim_id) for claim_id in shown}
    if include_evidence:
        for claim_id, found in supports.items():
            for item in found:
                graph.evidence(claim_id, item)
    _relations(graph, records, supports)

    sizes = Counter(node.cluster_id for node in graph.nodes.values())
    return GraphPayload(
        revision=records.state.revision,
        generated_at=records.now,
        nodes=list(graph.nodes.values()),
        edges=_edges(graph),
        clusters=[
            GraphCluster(id=key, label=name, basis=ClusterBasis.PROJECT, size=sizes[key])
            for key, name in graph.projects.items()
            if key in sizes
        ],
        truncated=graph.truncated,
        synthetic=_demonstration_only(supports),
    )


# Grouping by source: which tool or kind of note supports a memory, then its project or note.


@dataclass(frozen=True)
class _Cluster:
    id: str
    label: str
    basis: ClusterBasis
    parent: "_Cluster | None" = None


_SHARED = _Cluster("source:shared", "Shared", ClusterBasis.SHARED)
_UNCLASSIFIED = _Cluster("source:unclassified", "Unclassified", ClusterBasis.UNCLASSIFIED)
_DOCUMENTS = _Cluster("source:documents", "Documents & notes", ClusterBasis.SOURCE)
_AGENTS = {
    AgentKind.CLAUDE_CODE: _Cluster("source:claude-code", "Claude Code", ClusterBasis.SOURCE),
    AgentKind.CODEX: _Cluster("source:codex", "Codex", ClusterBasis.SOURCE),
    AgentKind.WEB: _DOCUMENTS,
    AgentKind.IMPORT: _DOCUMENTS,
}
_DEMO = "source:demo"
_ALPHANUMERIC = re.compile(r"[^\W_]+")


def _source_of(session: SessionRecord) -> _Cluster:
    """The top cluster of a session."""
    if session.agent_kind is AgentKind.MCP:
        label = session.agent_label or "Other tool"
        slug = "-".join(_ALPHANUMERIC.findall(label.lower())) or "tool"
        suffix = hashlib.sha256(label.encode()).hexdigest()[:12]
        return _Cluster(f"source:mcp:{slug}-{suffix}", label, ClusterBasis.SOURCE)
    if session.agent_kind is not AgentKind.DEMO:
        return _AGENTS[session.agent_kind]
    slug = "-".join(_ALPHANUMERIC.findall((session.author_label or "").lower()))
    if not slug:
        return _Cluster(_DEMO, "Demonstration (synthetic)", ClusterBasis.SOURCE)
    return _Cluster(f"{_DEMO}:{slug}", f"{session.author_label} (synthetic)", ClusterBasis.SOURCE)


def _collection(top: _Cluster, session: SessionRecord, project: str) -> _Cluster:
    """A project inside a top cluster; documents are collected by note (session) instead."""
    if top.id == _DOCUMENTS.id:
        label = session.title or f"Note of {session.submitted_at.astimezone(UTC):%Y-%m-%d}"
        return _Cluster(f"{top.id}|session:{session.id}", label, ClusterBasis.COLLECTION, top)
    return _Cluster(f"{top.id}|project:{normalize.name(project)}", project, ClusterBasis.COLLECTION, top)


@dataclass(frozen=True)
class _Place:
    home: _Cluster  # the collection that holds the memory, or Unclassified
    sources: tuple[_Cluster, ...] = ()  # the top clusters that contributed to it
    synthetic: bool = False


def _place(claim: ClaimRecord, supports: list[Support]) -> _Place:
    """Echoes of E-BRAIN do not make a source contribute, unless there is nothing else."""
    supporting = [s for s in supports if s.record.role is SupportRole.SUPPORTS]
    counted = [s for s in supporting if not s.evidence.is_ebrain_echo] or supporting or supports
    if not counted:
        return _Place(_UNCLASSIFIED)
    found: dict[str, tuple[_Cluster, list[Support]]] = {}
    for item in counted:
        source = _source_of(item.session)
        found.setdefault(source.id, (source, []))[1].append(item)
    real = [key for key in found if not key.startswith(_DEMO)]  # demonstration data never makes a real memory Shared
    keys = sorted(real or found)
    sources = tuple(found[key][0] for key in keys)
    top = sources[0] if len(sources) == 1 else _SHARED
    # Only a note collection depends on which session is taken, and a note is never in Shared.
    earliest = min(found[keys[0]][1], key=lambda s: (s.evidence.observed_at, str(s.evidence.id)))
    return _Place(
        home=_collection(top, earliest.session, claim.project),
        sources=sources,
        synthetic=all(s.session.agent_kind is AgentKind.DEMO for s in counted),
    )


@dataclass
class _SourceBuilder(_Builder):
    clusters: dict[str, _Cluster] = field(default_factory=dict)

    def register(self, cluster: _Cluster) -> str:
        if cluster.parent is not None:
            self.register(cluster.parent)
        return self.clusters.setdefault(cluster.id, cluster).id

    def session_place(self, session: SessionRecord) -> tuple[str, list[str]]:
        source = _source_of(session)
        return self.register(_collection(source, session, session.project)), [source.id]

    def placed(self, memory: MemoryAt, place: _Place, evidence: list[Support], pinned: bool) -> bool:
        """A memory enters together with its evidence and sessions. A pinned one may enter without them."""
        node = f"memory:{memory.claim.id}"
        together = {node} | {f"evidence:{s.evidence.id}" for s in evidence}
        together |= {f"session:{s.session.id}" for s in evidence}
        if not self.room(*together):
            if not (pinned and self.room(node)):
                return False
            evidence = []
        self.nodes[node] = _memory_node(memory, self.register(place.home)).model_copy(
            update={
                "subject": memory.claim.subject_label,
                "project": memory.claim.project,
                "sources": [self.register(source) for source in place.sources],
                "synthetic": place.synthetic,
            }
        )
        for item in evidence:
            self.evidence(memory.claim.id, item)
        return True


def build_sources(
    records: Records, project: str | None, include_evidence: bool, limit: int, pins: Sequence[UUID] = ()
) -> GraphPayload:
    """Grouped by contributing source, then by project or note. A memory is one node, never copied per source."""
    memories = _eligible(records, project, pins)
    supports = {m.claim.id: records.supports_now(m.claim.id) for m in memories}
    places = {m.claim.id: _place(m.claim, supports[m.claim.id]) for m in memories}
    graph = _SourceBuilder(limit)
    shown: dict[UUID, list[Support]] = {}
    for memory in memories:
        claim_id = memory.claim.id
        evidence = supports[claim_id] if include_evidence else []
        if graph.placed(memory, places[claim_id], evidence, claim_id in pins):
            shown[claim_id] = supports[claim_id]
    _relations(graph, records, shown)

    sizes = Counter(node.cluster_id for node in graph.nodes.values())
    totals = Counter(place.home.id for place in places.values())  # shown or not
    for place in places.values():
        if place.home.parent is not None:
            totals[place.home.parent.id] += 1
    for cluster in graph.clusters.values():
        if cluster.parent is not None:
            sizes[cluster.parent.id] += sizes[cluster.id]
    return GraphPayload(
        revision=records.state.revision,
        generated_at=records.now,
        nodes=list(graph.nodes.values()),
        edges=_edges(graph),
        clusters=[
            GraphCluster(
                id=c.id,
                label=c.label,
                basis=c.basis,
                size=sizes[c.id],
                parent_id=c.parent.id if c.parent else None,
                total=totals[c.id],
            )
            for c in graph.clusters.values()
        ],
        truncated=graph.truncated,
        omitted_memories=len(memories) - len(shown),
        synthetic=_demonstration_only(shown),
    )
