"""The release's before-and-after record comparison, through the real API on a disposable database."""

import sys

from test_mcp_server import ROOT, signed_in

sys.path.insert(0, str(ROOT / "scripts"))

import workspace_snapshot  # noqa: E402

from ebrain.cli.connection import Connection  # noqa: E402


def test_the_snapshot_holds_ids_only_and_reports_a_change(world, store, api):
    signed_in(world, api, store, "claude-code")
    connection = Connection(store, "claude-code")
    before = workspace_snapshot.snapshot(connection)
    assert workspace_snapshot.differences(before, workspace_snapshot.snapshot(connection)) == []
    changed = {**before, "sessions": [*before["sessions"], "synthetic-new-id"]}
    assert workspace_snapshot.differences(before, changed) == ["sessions: 0 missing, 1 added"]
