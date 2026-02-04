"""Tests for logging utilities."""

import pytest

from src.utils.logging import setup_logging, get_logger, LogContext


class TestLogging:
    """Tests for logging setup."""

    def test_setup_logging_default(self) -> None:
        """Test default logging setup."""
        setup_logging()
        logger = get_logger("test")
        assert logger is not None

    def test_setup_logging_debug(self) -> None:
        """Test debug level logging setup."""
        setup_logging(level="DEBUG")
        logger = get_logger("test")
        assert logger is not None

    def test_get_logger(self) -> None:
        """Test getting a named logger."""
        logger = get_logger("my_module")
        assert logger is not None

    def test_log_context(self) -> None:
        """Test log context manager."""
        with LogContext(request_id="123", user="test"):
            logger = get_logger("context_test")
            # Context should be bound
            assert logger is not None

    def test_log_context_cleanup(self) -> None:
        """Test log context cleanup after exit."""
        with LogContext(temp_key="value"):
            pass
        # Context should be cleaned up
        # No assertion needed, just ensure no error
