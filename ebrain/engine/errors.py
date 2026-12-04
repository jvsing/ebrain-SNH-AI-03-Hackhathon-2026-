"""Errors the persistence layer maps to responses. Messages carry no content."""


class ForgetTargetNotFound(LookupError):
    """The target does not exist or is already forgotten (404)."""


class RevisionConflict(ValueError):
    """The state changed since the preview, so nothing may be written (409 REVISION_CONFLICT)."""
