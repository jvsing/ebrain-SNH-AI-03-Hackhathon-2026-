"""Failures shown to a person or an agent. A message never holds a token, a code, a verifier or a key."""


class CliError(Exception):
    """Safe to print."""


class LoginRequired(CliError):
    """There is no usable session for this agent connection."""


class Unavailable(CliError):
    """A server could not be asked, or could not answer now. Nothing local was discarded."""


def clean(text: str) -> str:
    """Text that came from a server, without control characters that could rewrite a terminal."""
    return "".join(c for c in text if c == "\n" or c.isprintable())
