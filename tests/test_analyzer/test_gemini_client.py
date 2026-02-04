"""Tests for GeminiClient."""

import pytest
from unittest.mock import AsyncMock, Mock, patch, ANY
from src.analyzer.gemini_client import GeminiClient


@pytest.fixture
def mock_genai_client():
    """Mock google.genai.Client."""
    with patch("src.analyzer.gemini_client.genai.Client") as mock:
        client_instance = Mock()
        aio_mock = Mock()
        models_mock = Mock()
        models_mock.generate_content = AsyncMock()
        aio_mock.models = models_mock
        client_instance.aio = aio_mock
        mock.return_value = client_instance
        yield mock


class TestGeminiClientInit:
    """Test GeminiClient initialization."""

    def test_init_with_default_model(self, mock_genai_client):
        """Should initialize with default model."""
        client = GeminiClient(api_key="test-key")

        assert client.model == "gemini-3-flash-preview"
        mock_genai_client.assert_called_once_with(api_key="test-key")

    def test_init_with_custom_model(self, mock_genai_client):
        """Should initialize with custom model."""
        client = GeminiClient(api_key="test-key", model="gemini-3-pro")

        assert client.model == "gemini-3-pro"
        mock_genai_client.assert_called_once_with(api_key="test-key")


class TestGeminiClientGenerate:
    """Test GeminiClient.generate method."""

    @pytest.mark.asyncio
    async def test_generate_with_defaults(self, mock_genai_client):
        """Should generate content with default parameters."""
        # Setup mock response
        mock_response = Mock()
        mock_response.text = '{"result": "test"}'
        mock_genai_client.return_value.aio.models.generate_content.return_value = mock_response

        client = GeminiClient(api_key="test-key")
        result = await client.generate("test prompt")

        assert result == '{"result": "test"}'
        mock_genai_client.return_value.aio.models.generate_content.assert_called_once_with(
            model="gemini-3-flash-preview",
            contents="test prompt",
            config=ANY,  # GenerateContentConfig object
        )

    @pytest.mark.asyncio
    async def test_generate_with_custom_params(self, mock_genai_client):
        """Should generate content with custom parameters."""
        mock_response = Mock()
        mock_response.text = '{"advanced": "result"}'
        mock_genai_client.return_value.aio.models.generate_content.return_value = mock_response

        client = GeminiClient(api_key="test-key", model="gemini-3-pro")
        result = await client.generate(
            prompt="complex prompt",
            max_output_tokens=2048,
            response_mime_type="text/plain"
        )

        assert result == '{"advanced": "result"}'
        mock_genai_client.return_value.aio.models.generate_content.assert_called_once_with(
            model="gemini-3-pro",
            contents="complex prompt",
            config=ANY,  # GenerateContentConfig object
        )

    @pytest.mark.asyncio
    async def test_generate_handles_api_error(self, mock_genai_client):
        """Should propagate API errors."""
        mock_genai_client.return_value.aio.models.generate_content.side_effect = Exception("API Error")

        client = GeminiClient(api_key="test-key")

        with pytest.raises(Exception, match="API Error"):
            await client.generate("test prompt")

    @pytest.mark.asyncio
    async def test_generate_empty_response(self, mock_genai_client):
        """Should handle empty response text."""
        mock_response = Mock()
        mock_response.text = ""
        mock_genai_client.return_value.aio.models.generate_content.return_value = mock_response

        client = GeminiClient(api_key="test-key")
        result = await client.generate("test prompt")

        assert result == ""
