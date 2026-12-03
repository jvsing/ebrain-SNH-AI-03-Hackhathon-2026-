"""Privileged or unsafe configuration stops the service; missing configuration leaves it closed."""

import base64
import json
import secrets

import pytest

from ebrain.settings import ConfigurationError, load

GOOD = {
    "APP_URL": "https://ebrain.example",
    "SUPABASE_URL": "https://synthetic.supabase.co",
    "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_synthetic",
    "DATABASE_URL": "postgresql://ebrain_app.ref@pooler.example:5432/postgres?sslmode=require",
    "DATABASE_PASSWORD": "synthetic",
}


def jwt_with(role):
    payload = base64.urlsafe_b64encode(json.dumps({"role": role}).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJIUzI1NiJ9.{payload}.sig"


def test_good_configuration_and_render_defaults():
    settings = load(GOOD)
    assert settings.auth and settings.database and settings.auth.issuer == "https://synthetic.supabase.co/auth/v1"
    assert load({"RENDER_EXTERNAL_URL": "https://x.onrender.com/", "PORT": "10000"}).app_url == "https://x.onrender.com"
    assert load({"RENDER_EXTERNAL_HOSTNAME": "y.onrender.com"}).app_url == "https://y.onrender.com"
    assert load(GOOD | {"SUPABASE_PUBLISHABLE_KEY": jwt_with("anon")}).auth


def test_missing_values_leave_features_closed():
    settings = load({})
    assert settings.auth is None and settings.database is None


@pytest.mark.parametrize(
    "change",
    [
        {"SUPABASE_PUBLISHABLE_KEY": "sb_secret_synthetic"},
        {"SUPABASE_PUBLISHABLE_KEY": jwt_with("service_role")},
        {"DATABASE_URL": "postgresql://postgres.ref@pooler.example:5432/postgres?sslmode=require"},
        {"DATABASE_URL": "postgresql://ebrain_app.ref:secret@pooler.example:5432/postgres?sslmode=require"},
        {"DATABASE_URL": "postgresql://ebrain_app.ref@pooler.example:5432/postgres"},
        {"SUPABASE_URL": "http://synthetic.supabase.co"},
        {"APP_URL": "http://ebrain.example"},
    ],
)
def test_unsafe_configuration_is_refused_without_echoing_values(change):
    with pytest.raises(ConfigurationError) as error:
        load(GOOD | change)
    assert not any(value in str(error.value) for value in change.values())


def test_local_relaxations_need_the_local_flag_and_a_local_host():
    local = {"SUPABASE_URL": "http://127.0.0.1:54321", "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_x"}
    with pytest.raises(ConfigurationError):
        load(local)
    assert load(local | {"EBRAIN_ENV": "local"}).auth
    with pytest.raises(ConfigurationError):
        load({"EBRAIN_ENV": "local", "APP_URL": "http://ebrain.example"})


def test_the_fingerprint_key_is_optional_never_defaulted_and_never_shown():
    assert load(GOOD).fingerprint_key is None
    value = secrets.token_urlsafe(32)  # generated per run
    settings = load(GOOD | {"EBRAIN_FINGERPRINT_KEY": value})
    assert settings.fingerprint_key == value.encode()
    assert value not in repr(settings)
    with pytest.raises(ConfigurationError) as refused:
        load(GOOD | {"EBRAIN_FINGERPRINT_KEY": value[:12]})
    assert value[:12] not in str(refused.value)
