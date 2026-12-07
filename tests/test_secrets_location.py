"""Local secrets never live in a synchronized folder or inside the repository."""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import envfile  # noqa: E402


@pytest.mark.parametrize(
    "folder", [ROOT / "secrets", Path("C:/Users/x/OneDrive/Desktop/keys"), Path("/home/x/Dropbox/keys")]
)
def test_synchronized_or_in_repository_locations_are_refused(folder):
    with pytest.raises(SystemExit):
        envfile.require_private_location(folder)


def test_a_private_folder_is_accepted(tmp_path):
    envfile.require_private_location(tmp_path)


def test_default_location_is_outside_the_repository():
    assert ROOT not in envfile.SECRETS_DIR.resolve().parents


def test_server_has_no_model_sdk_credential_setting_or_provider_endpoint():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert not re.search(
        r"(?im)^\s*(openai|anthropic|google-genai|google-generativeai|litellm)\s*[=<>!~]", requirements
    )
    settings = (ROOT / "ebrain/settings.py").read_text(encoding="utf-8")
    assert not re.search(r'"[A-Z_]*(OPENAI|ANTHROPIC|GEMINI|API_KEY)[A-Z_]*"', settings)
    provider_hosts = re.compile(r"https?://(api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com)")
    for file in (ROOT / "ebrain").rglob("*.py"):
        assert not provider_hosts.search(file.read_text(encoding="utf-8")), file
