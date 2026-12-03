"""Half-open time intervals [start, end). None means unbounded."""

from collections.abc import Iterable
from datetime import UTC, datetime

LOW = datetime.min.replace(tzinfo=UTC)
HIGH = datetime.max.replace(tzinfo=UTC)

Span = tuple[datetime, datetime]


def span(start: datetime | None, end: datetime | None) -> Span:
    return (LOW if start is None else start, HIGH if end is None else end)


def bounds(item: Span) -> tuple[datetime | None, datetime | None]:
    return (None if item[0] == LOW else item[0], None if item[1] == HIGH else item[1])


def union(items: Iterable[Span]) -> list[Span]:
    merged: list[Span] = []
    for start, end in sorted(i for i in items if i[0] < i[1]):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def subtract(base: Iterable[Span], remove: Iterable[Span]) -> list[Span]:
    cuts = union(remove)
    result: list[Span] = []
    for start, end in union(base):
        cursor = start
        for low, high in cuts:
            if high <= cursor or low >= end:
                continue
            if low > cursor:
                result.append((cursor, low))
            cursor = max(cursor, high)
        if cursor < end:
            result.append((cursor, end))
    return result


def intersect(left: Iterable[Span], right: Iterable[Span]) -> list[Span]:
    others = union(right)
    return union((max(a, c), min(b, d)) for a, b in union(left) for c, d in others if max(a, c) < min(b, d))
