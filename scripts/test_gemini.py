#!/usr/bin/env python3
"""Test Gemini API connection."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.config import get_settings


async def test_gemini() -> None:
    """Test Gemini API with a simple request."""
    try:
        from google import genai
    except ImportError:
        print("Error: google-genai not installed. Run: pip install google-genai")
        sys.exit(1)

    settings = get_settings()

    if not settings.gemini_api_key:
        print("Error: GEMINI_API_KEY must be set in .env")
        sys.exit(1)

    client = genai.Client(api_key=settings.gemini_api_key)

    print("Testing Gemini 3 Flash...")
    try:
        response = await client.aio.models.generate_content(
            model=settings.flash_model,
            contents="Say 'Hello, Blockchain Trend Reporter!' in Korean.",
            config={
                "thinking_level": "low",
                "max_output_tokens": 100,
            }
        )
        print(f"✅ Flash model response: {response.text}")
    except Exception as e:
        print(f"❌ Flash model failed: {e}")
        # Try fallback
        print("\nTrying fallback model...")
        try:
            response = await client.aio.models.generate_content(
                model=settings.fallback_model,
                contents="Say 'Hello, Blockchain Trend Reporter!' in Korean.",
            )
            print(f"✅ Fallback model response: {response.text}")
        except Exception as e2:
            print(f"❌ Fallback model also failed: {e2}")
            sys.exit(1)

    print("\nTesting Gemini 3 Pro...")
    try:
        response = await client.aio.models.generate_content(
            model=settings.pro_model,
            contents="Briefly explain what zero-knowledge proofs are in 2 sentences.",
            config={
                "thinking_level": "high",
                "max_output_tokens": 200,
            }
        )
        print(f"✅ Pro model response: {response.text}")
    except Exception as e:
        print(f"⚠️ Pro model failed (may need higher tier): {e}")


if __name__ == "__main__":
    asyncio.run(test_gemini())
