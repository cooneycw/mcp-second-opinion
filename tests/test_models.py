"""Model table checks. They need no API keys and make no network calls."""
import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import server  # noqa: E402
from config import Config  # noqa: E402

UNKNOWN_PRICE = Config.get_pricing("no-such-model")


@pytest.mark.parametrize("key", Config.AVAILABLE_MODELS)
def test_every_model_has_a_price(key):
    assert Config.get_pricing(Config.AVAILABLE_MODELS[key]["model_id"]) != UNKNOWN_PRICE


@pytest.mark.parametrize("model", [
    Config.GEMINI_MODEL_PRIMARY, Config.GEMINI_MODEL_FALLBACK, Config.GEMINI_MODEL_IMAGE,
    Config.OPENAI_MODEL_FALLBACK, Config.ANTHROPIC_MODEL_FALLBACK,
])
def test_primary_and_fallback_models_have_a_price(model):
    assert Config.get_pricing(model) != UNKNOWN_PRICE


def test_aliases_point_at_real_models_and_hide_none():
    assert set(Config.MODEL_ALIASES.values()) <= set(Config.AVAILABLE_MODELS)
    assert not set(Config.MODEL_ALIASES) & set(Config.AVAILABLE_MODELS)


def test_default_models_exist():
    assert set(Config.DEFAULT_MODELS) <= set(Config.AVAILABLE_MODELS)


def test_aliases_resolve_in_order_without_duplicates():
    assert Config.resolve_model_keys(["codex", "gemini-3-pro", "o3", "bogus"]) == ["gpt-sol", "gemini-carbon", "bogus"]


def test_reviews_resolve_aliases_and_report_unknown_keys(monkeypatch):
    async def fake(prompt, model_id, max_tokens):
        return "looks fine", model_id

    monkeypatch.setattr(Config, "OPENAI_API_KEY", "test")
    monkeypatch.setattr(Config, "ALWAYS_CONSULT_MODELS", [])
    monkeypatch.setattr(server, "get_openai_streaming_response", fake)
    result = asyncio.run(server.get_multi_model_responses("x", ["codex", "o3", "bogus"]))
    assert [r["model_id"] for r in result["responses"]] == [Config.OPENAI_MODEL_SOL]
    assert result["responses"][0]["fallback_from"] is None
    assert result["invalid_models"] == ["bogus"]


def test_a_substituted_model_is_reported(monkeypatch):
    async def fake(prompt, model_id, max_tokens):
        return "looks fine", Config.OPENAI_MODEL_FALLBACK

    monkeypatch.setattr(Config, "OPENAI_API_KEY", "test")
    monkeypatch.setattr(server, "get_openai_streaming_response", fake)
    result = asyncio.run(server.get_single_model_response("x", "gpt-sol"))
    assert result["fallback_from"] == Config.OPENAI_MODEL_SOL


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://192.168.4.82/", "http://localhost/", "file:///etc/passwd"])
def test_internal_addresses_stay_blocked(url):
    assert Config.is_url_allowed(url, ["127.0.0.1", "192.168.4.82", "localhost"])[0] == "blocked"
