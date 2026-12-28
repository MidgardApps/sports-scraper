"""The names of the model variables."""

import pytest

from sports_api.config import Settings
from sports_api.llm_profiles import environment_profile


def test_the_names_before_1_8_0_are_gone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Release 2.0.0 reads only the new names."""
    monkeypatch.setenv("LLM_MODEL", "old-shared")
    monkeypatch.setenv("LLM_API_KEY", "old-key")
    monkeypatch.setenv("LLM_ANALYSIS_MODEL", "old-claude")
    assert not environment_profile(Settings(), "worker").ready
    monkeypatch.setenv("LLM_DEFAULT_MODEL", "new-shared")
    monkeypatch.setenv("LLM_DEFAULT_API_KEY", "new-key")
    worker = environment_profile(Settings(), "worker")
    assert (worker.model, worker.key.get_secret_value()) == ("new-shared", "new-key")
    assert environment_profile(Settings(), "analysis").model == "new-shared"


def test_only_the_regulamento_can_have_a_key() -> None:
    """Its key serves no other use, so the crawler and the pre-fill stay off."""
    only = Settings.model_validate(
        {
            "llm_regulamento_provider": "anthropic",
            "llm_regulamento_model": "claude-sonnet-5-6",
            "llm_regulamento_api_key": "claude-key",
        }
    )
    assert environment_profile(only, "analysis").ready
    assert not environment_profile(only, "worker").ready
    assert not environment_profile(only, "prefill").ready
