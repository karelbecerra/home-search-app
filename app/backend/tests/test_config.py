import pytest

from home_search_api.config import ConfigError, Settings, check_serving_config

STRONG = "k" * 32
OTHER = "o" * 43


def _error(**kwargs: object) -> str:
    with pytest.raises(ConfigError) as exc_info:
        check_serving_config(Settings(**kwargs))  # type: ignore[arg-type]
    return str(exc_info.value)


def test_keys_are_parsed_from_a_comma_separated_list() -> None:
    settings = Settings(api_keys=f" {STRONG} , {OTHER} ,")  # type: ignore[arg-type]
    assert [k.get_secret_value() for k in settings.api_keys] == [STRONG, OTHER]
    check_serving_config(settings)


def test_keys_are_read_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HS_API_KEYS", f"{STRONG},{OTHER}")
    monkeypatch.setenv("HS_CORS_ORIGINS", "http://localhost:3000")
    settings = Settings()
    assert len(settings.api_keys) == 2
    assert settings.cors_origins == ["http://localhost:3000"]


def test_keys_are_hidden_in_repr() -> None:
    settings = Settings(api_keys=STRONG)  # type: ignore[arg-type]
    assert STRONG not in repr(settings)
    assert STRONG not in str(settings)


def test_missing_keys_are_rejected_naming_the_setting() -> None:
    assert "HS_API_KEYS" in _error(api_keys="")


def test_weak_key_is_rejected_without_echoing_it() -> None:
    weak = "short-key!"
    message = _error(api_keys=f"{STRONG},{weak}")
    assert "HS_API_KEYS" in message
    assert weak not in message
    assert STRONG not in message


def test_wildcard_cors_origin_is_rejected() -> None:
    message = _error(api_keys=STRONG, cors_origins="http://localhost:3000,*")
    assert "HS_CORS_ORIGINS" in message


def test_secure_defaults() -> None:
    settings = Settings(api_keys=STRONG)  # type: ignore[arg-type]
    assert settings.enable_docs is False
    assert settings.cors_origins == []
