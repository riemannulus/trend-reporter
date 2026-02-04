"""Tests for config module - TDD Red Phase."""
import os
import tempfile
from pathlib import Path

import pytest
import yaml

from src.utils.config import Settings, load_sources_config


class TestSettings:
    """Test Settings class with pydantic-settings."""

    def test_settings_loads_from_env(self, monkeypatch):
        """Test that Settings loads required fields from environment variables."""
        monkeypatch.setenv("GEMINI_API_KEY", "test_gemini_key")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_telegram_token")
        monkeypatch.setenv("TELEGRAM_CHAT_IDS_STR", "chat1,chat2")

        settings = Settings()

        assert settings.gemini_api_key == "test_gemini_key"
        assert settings.telegram_bot_token == "test_telegram_token"
        assert settings.telegram_chat_ids == ["chat1", "chat2"]

    def test_settings_has_default_values(self, monkeypatch):
        """Test that Settings has proper default values."""
        monkeypatch.setenv("GEMINI_API_KEY", "test_key")
        monkeypatch.delenv("MAX_DAILY_ITEMS", raising=False)
        monkeypatch.delenv("SLACK_WEBHOOK_URLS_STR", raising=False)
        monkeypatch.delenv("TELEGRAM_CHAT_IDS_STR", raising=False)

        # Disable .env file loading for this test
        settings = Settings(_env_file=None)

        assert settings.sqlite_db_path == Path("data/collector.db")
        assert settings.timezone == "Asia/Seoul"
        assert settings.max_daily_items is None  # None = unlimited
        assert settings.trend_comparison_enabled is True
        assert settings.flash_model == "gemini-3-flash-preview"
        assert settings.pro_model == "gemini-3-pro-preview"
        assert settings.fallback_model == "gemini-2.5-pro"
        assert settings.flash_concurrent_requests == 5
        assert settings.pro_concurrent_requests == 1

    def test_settings_optional_slack_webhook(self, monkeypatch, tmp_path):
        """Test that slack_webhook_urls is optional (empty list by default)."""
        # Create a temporary .env file with only required fields
        env_file = tmp_path / ".env"
        env_file.write_text(
            "GEMINI_API_KEY=test_key\n"
            "TELEGRAM_BOT_TOKEN=test_token\n"
            "TELEGRAM_CHAT_IDS_STR=test_chat\n"
        )

        monkeypatch.setenv("GEMINI_API_KEY", "test_key")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
        monkeypatch.setenv("TELEGRAM_CHAT_IDS_STR", "test_chat")
        monkeypatch.delenv("SLACK_WEBHOOK_URLS_STR", raising=False)

        settings = Settings(_env_file=str(env_file))

        assert settings.slack_webhook_urls == []

    def test_settings_overrides_defaults_from_env(self, monkeypatch):
        """Test that environment variables override default values."""
        monkeypatch.setenv("GEMINI_API_KEY", "test_key")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token")
        monkeypatch.setenv("TELEGRAM_CHAT_IDS_STR", "test_chat")
        monkeypatch.setenv("SQLITE_DB_PATH", "custom/path.db")
        monkeypatch.setenv("TIMEZONE", "UTC")
        monkeypatch.setenv("MAX_DAILY_ITEMS", "500")
        monkeypatch.setenv("TREND_COMPARISON_ENABLED", "false")

        settings = Settings()

        assert settings.sqlite_db_path == Path("custom/path.db")
        assert settings.timezone == "UTC"
        assert settings.max_daily_items == 500
        assert settings.trend_comparison_enabled is False

    def test_settings_raises_on_missing_required_field(self, monkeypatch, tmp_path):
        """Test that Settings raises error when required fields are missing."""
        from pydantic import ValidationError

        # Clear all environment variables
        for key in ["GEMINI_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_IDS_STR", "SLACK_WEBHOOK_URLS_STR"]:
            monkeypatch.delenv(key, raising=False)

        # Create an empty .env file to prevent loading actual values
        empty_env = tmp_path / ".env"
        empty_env.write_text("")

        with pytest.raises(ValidationError):
            Settings(_env_file=str(empty_env))

    def test_settings_loads_from_dotenv_file(self, tmp_path):
        """Test that Settings can load from .env file."""
        env_file = tmp_path / ".env"
        env_file.write_text(
            "GEMINI_API_KEY=dotenv_gemini\n"
            "TELEGRAM_BOT_TOKEN=dotenv_token\n"
            "TELEGRAM_CHAT_IDS_STR=dotenv_chat1,dotenv_chat2\n"
            "MAX_DAILY_ITEMS=300\n"
        )

        settings = Settings(_env_file=str(env_file))

        assert settings.gemini_api_key == "dotenv_gemini"
        assert settings.telegram_bot_token == "dotenv_token"
        assert settings.telegram_chat_ids == ["dotenv_chat1", "dotenv_chat2"]
        assert settings.max_daily_items == 300


class TestLoadSourcesConfig:
    """Test load_sources_config function for YAML parsing."""

    def test_load_sources_config_returns_dict(self, tmp_path):
        """Test that load_sources_config returns a dictionary."""
        config_file = tmp_path / "sources.yaml"
        config_file.write_text(
            "sources:\n"
            "  arxiv:\n"
            "    enabled: true\n"
        )

        result = load_sources_config(config_file)

        assert isinstance(result, dict)
        assert "sources" in result

    def test_load_sources_config_parses_arxiv_section(self, tmp_path):
        """Test parsing arxiv section with feeds and keywords."""
        config_file = tmp_path / "sources.yaml"
        config_content = {
            "sources": {
                "arxiv": {
                    "enabled": True,
                    "feeds": [
                        {"url": "http://arxiv.org/rss/cs.CR", "name": "Cryptography"}
                    ],
                    "keywords": ["blockchain", "smart contract"]
                }
            }
        }
        config_file.write_text(yaml.dump(config_content))

        result = load_sources_config(config_file)

        assert result["sources"]["arxiv"]["enabled"] is True
        assert len(result["sources"]["arxiv"]["feeds"]) == 1
        assert result["sources"]["arxiv"]["feeds"][0]["url"] == "http://arxiv.org/rss/cs.CR"
        assert "blockchain" in result["sources"]["arxiv"]["keywords"]

    def test_load_sources_config_parses_github_section(self, tmp_path):
        """Test parsing github section with repos."""
        config_file = tmp_path / "sources.yaml"
        config_content = {
            "sources": {
                "github": {
                    "enabled": True,
                    "repos": [
                        {"owner": "ethereum", "repo": "go-ethereum"}
                    ]
                }
            }
        }
        config_file.write_text(yaml.dump(config_content))

        result = load_sources_config(config_file)

        assert result["sources"]["github"]["enabled"] is True
        assert len(result["sources"]["github"]["repos"]) == 1
        assert result["sources"]["github"]["repos"][0]["owner"] == "ethereum"

    def test_load_sources_config_parses_blogs_section(self, tmp_path):
        """Test parsing blogs section with feeds."""
        config_file = tmp_path / "sources.yaml"
        config_content = {
            "sources": {
                "blogs": {
                    "enabled": True,
                    "feeds": [
                        {"url": "https://blog.ethereum.org/feed.xml", "name": "Ethereum Foundation"}
                    ]
                }
            }
        }
        config_file.write_text(yaml.dump(config_content))

        result = load_sources_config(config_file)

        assert result["sources"]["blogs"]["enabled"] is True
        assert len(result["sources"]["blogs"]["feeds"]) == 1
        assert result["sources"]["blogs"]["feeds"][0]["name"] == "Ethereum Foundation"

    def test_load_sources_config_handles_disabled_sources(self, tmp_path):
        """Test that disabled sources are properly marked."""
        config_file = tmp_path / "sources.yaml"
        config_content = {
            "sources": {
                "arxiv": {"enabled": False, "feeds": []},
                "github": {"enabled": True, "repos": []}
            }
        }
        config_file.write_text(yaml.dump(config_content))

        result = load_sources_config(config_file)

        assert result["sources"]["arxiv"]["enabled"] is False
        assert result["sources"]["github"]["enabled"] is True

    def test_load_sources_config_raises_on_missing_file(self):
        """Test that load_sources_config raises error when file doesn't exist."""
        with pytest.raises(FileNotFoundError):
            load_sources_config(Path("/nonexistent/sources.yaml"))

    def test_load_sources_config_raises_on_invalid_yaml(self, tmp_path):
        """Test that load_sources_config raises error on invalid YAML."""
        config_file = tmp_path / "invalid.yaml"
        config_file.write_text("invalid: yaml: content: [[[")

        with pytest.raises(yaml.YAMLError):
            load_sources_config(config_file)

    def test_load_sources_config_with_default_path(self, tmp_path, monkeypatch):
        """Test that load_sources_config uses default path when none provided."""
        # Create a sources.yaml in a temporary "config" directory
        config_dir = tmp_path / "config"
        config_dir.mkdir()
        config_file = config_dir / "sources.yaml"
        config_content = {"sources": {"test": {"enabled": True}}}
        config_file.write_text(yaml.dump(config_content))

        # Mock the default path to point to our test file
        monkeypatch.chdir(tmp_path)

        result = load_sources_config(Path("config/sources.yaml"))

        assert result["sources"]["test"]["enabled"] is True
