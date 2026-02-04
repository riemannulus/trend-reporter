#!/usr/bin/env python3
"""Test Telegram bot connection and send a test message."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.config import get_settings


async def test_telegram() -> None:
    """Send a test message to Telegram."""
    try:
        from aiogram import Bot
    except ImportError:
        print("Error: aiogram not installed. Run: pip install aiogram")
        sys.exit(1)

    settings = get_settings()

    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        print("Error: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env")
        sys.exit(1)

    bot = Bot(token=settings.telegram_bot_token)

    test_message = """
🧪 *Trend Reporter 테스트 메시지*

━━━━━━━━━━━━━━━━━━━━━━

✅ Telegram 연결 성공!

이 메시지가 보인다면 설정이 올바르게 되어 있습니다.

━━━━━━━━━━━━━━━━━━━━━━
🤖 Powered by Gemini 3
"""

    try:
        await bot.send_message(
            chat_id=settings.telegram_chat_id,
            text=test_message,
            parse_mode="Markdown",
        )
        print("✅ Test message sent successfully!")
        print(f"   Chat ID: {settings.telegram_chat_id}")
    except Exception as e:
        print(f"❌ Failed to send message: {e}")
        sys.exit(1)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(test_telegram())
