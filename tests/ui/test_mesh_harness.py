import sys
from pathlib import Path

import pytest

from scripts.benchmark_mesh_react import BUILD, serve_harness

from .conftest import unavailable

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mesh"))

import test_mesh_browser as streamlit_tests  # noqa: E402

HOST = '[data-testid="ebrain-mesh-host"]'
SCENARIOS = [
    streamlit_tests.test_the_universe_is_drawn_and_a_pointed_cluster_lights,
    streamlit_tests.test_levels_follow_zoom_with_hysteresis,
    streamlit_tests.test_positions_survive_a_reload_and_new_data,
    streamlit_tests.test_a_memory_that_changes_cluster_glides_there,
    streamlit_tests.test_a_removed_record_loses_its_panel_at_once,
    streamlit_tests.test_the_panel_the_evidence_view_and_focus,
    streamlit_tests.test_find_in_view,
    streamlit_tests.test_hostile_text_stays_text,
    streamlit_tests.test_a_project_grouped_payload_still_draws,
    streamlit_tests.test_without_a_canvas_the_records_stay_reachable,
]


@pytest.fixture(scope="module")
def harness():
    if not (BUILD / "harness.html").is_file():
        unavailable("Build frontend/dist-test before running the shared Mesh tests")
    with serve_harness() as url:
        yield url


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda callback: callback.__name__)
def test_shared_mesh_renderer(harness, ui_browser, scenario):
    scenario(ui_browser, harness, host=HOST)
