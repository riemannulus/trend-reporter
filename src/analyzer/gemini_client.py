"""Gemini API client wrapper."""

import logging
import warnings
from google import genai
from google.genai import types

# Suppress verbose AFC (Automatic Function Calling) logs from google-genai
logging.getLogger("google.genai").setLevel(logging.ERROR)
logging.getLogger("google.genai.models").setLevel(logging.ERROR)
logging.getLogger("google.adk").setLevel(logging.ERROR)
logging.getLogger("google").setLevel(logging.WARNING)

# Filter out AFC warnings
warnings.filterwarnings("ignore", message="AFC is enabled")


class GeminiClient:
    """Wrapper for Google Gemini API."""

    def __init__(self, api_key: str, model: str = "gemini-3-flash-preview"):
        """Initialize Gemini client.

        Args:
            api_key: Google AI API key
            model: Gemini model to use (default: gemini-3-flash-preview)
        """
        self.client = genai.Client(api_key=api_key)
        self.model = model

    async def generate(
        self,
        prompt: str,
        max_output_tokens: int = 1024,
        response_mime_type: str = "application/json",
        temperature: float = 0.85,
        top_p: float = 0.92,
        top_k: int = 45,
    ) -> str:
        """Generate content using Gemini API.

        Args:
            prompt: Input prompt for generation
            max_output_tokens: Maximum tokens in response
            response_mime_type: Expected response format
            temperature: Controls randomness (0.0-1.0). Higher = more diverse output.
            top_p: Nucleus sampling threshold. Higher = more diverse vocabulary.
            top_k: Limits vocabulary to top K tokens per step.

        Returns:
            Generated text response

        Raises:
            Exception: If API call fails
        """
        config = types.GenerateContentConfig(
            maxOutputTokens=max_output_tokens,
            responseMimeType=response_mime_type,
            temperature=temperature,
            topP=top_p,
            topK=top_k,
        )
        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )
        return response.text
