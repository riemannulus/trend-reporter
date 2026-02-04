"""Configuration management using pydantic-settings."""
from pathlib import Path
from typing import Optional

import yaml
from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_comma_separated(value: str | None) -> list[str]:
    """Parse comma-separated string into list of strings."""
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Keys (Required)
    gemini_api_key: str
    telegram_bot_token: Optional[str] = None

    # Multiple channels supported (comma-separated strings)
    telegram_chat_ids_str: Optional[str] = None
    slack_webhook_urls_str: Optional[str] = None

    @computed_field
    @property
    def telegram_chat_ids(self) -> list[str]:
        """Parse comma-separated Telegram chat IDs into list."""
        return parse_comma_separated(self.telegram_chat_ids_str)

    @computed_field
    @property
    def slack_webhook_urls(self) -> list[str]:
        """Parse comma-separated Slack webhook URLs into list."""
        return parse_comma_separated(self.slack_webhook_urls_str)

    # Database
    sqlite_db_path: Path = Path("data/collector.db")

    # Settings
    timezone: str = "Asia/Seoul"
    max_daily_items: Optional[int] = None  # None = unlimited
    trend_comparison_enabled: bool = True

    # Schedule Settings (24-hour format, e.g., "09:00" or "18:30")
    morning_report_time: str = "09:00"
    evening_report_time: str = "18:00"
    morning_report_enabled: bool = True
    evening_report_enabled: bool = True

    @computed_field
    @property
    def morning_report_hour(self) -> int:
        """Extract hour from morning report time."""
        return int(self.morning_report_time.split(":")[0])

    @computed_field
    @property
    def morning_report_minute(self) -> int:
        """Extract minute from morning report time."""
        return int(self.morning_report_time.split(":")[1])

    @computed_field
    @property
    def evening_report_hour(self) -> int:
        """Extract hour from evening report time."""
        return int(self.evening_report_time.split(":")[0])

    @computed_field
    @property
    def evening_report_minute(self) -> int:
        """Extract minute from evening report time."""
        return int(self.evening_report_time.split(":")[1])

    # Gemini Models
    flash_model: str = "gemini-3-flash-preview"
    pro_model: str = "gemini-3-pro-preview"
    fallback_model: str = "gemini-2.5-pro"

    # Rate Limits
    flash_concurrent_requests: int = 5
    pro_concurrent_requests: int = 1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )


def get_settings() -> Settings:
    """Get application settings singleton.

    Returns:
        Configured Settings instance loaded from environment variables.
    """
    return Settings()


def load_sources_config(config_path: Path = Path("config/sources.yaml")) -> dict:
    """Load and parse sources configuration from YAML file.

    Args:
        config_path: Path to the sources YAML configuration file

    Returns:
        Dictionary containing parsed configuration

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If YAML is invalid
    """
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    return config
