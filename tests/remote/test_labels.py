import pytest

from ebrain.remote.labels import tool_label


@pytest.mark.parametrize(
    ("source", "display"),
    [
        ("   OPENAI Connector  ", "ChatGPT"),
        ("claude  code", "Claude Code"),
        ("Claude", "Claude"),
        ("CURSOR", "Cursor"),
        ("codex CLI", "Codex"),
        ("Hermes", "Hermes"),
        ("Gemini", "Gemini CLI"),
        ("  ", "Other tool"),
        ("<new> \x00tool & 🦉", "Other: new tool 🦉"),
        ("Ａ ｂ", "Other: A b"),
        ("x" * 1000, "Other: " + "x" * 40),
    ],
)
def test_tool_label(source, display):
    assert tool_label(source) == display
