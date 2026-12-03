"""The objects shared by the HTTP routes and the Streamlit script, which run in one process (D-64)."""

import os
from dataclasses import dataclass
from functools import lru_cache

from ebrain.auth.browser import BrowserSignIn
from ebrain.auth.supabase import SupabaseAuth
from ebrain.settings import Settings, load


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    auth: SupabaseAuth | None
    signin: BrowserSignIn


def build(settings: Settings, auth: SupabaseAuth | None = None) -> Runtime:
    if auth is None and settings.auth is not None:
        auth = SupabaseAuth(settings.auth)
    return Runtime(settings, auth, BrowserSignIn(auth, settings.app_url))


@lru_cache(maxsize=1)
def runtime() -> Runtime:
    return build(load(os.environ))
