#!/usr/bin/env python3
"""Manual one-time execution of the trend reporter."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.main import create_orchestrator, run_once
from src.utils.config import get_settings
from src.utils.logging import setup_logging


async def main() -> None:
    """Run the trend reporter once."""
    setup_logging(level="INFO")

    settings = get_settings()
    orchestrator = await create_orchestrator(settings)

    report_type = sys.argv[1] if len(sys.argv) > 1 else "manual"

    print(f"Starting {report_type} report generation...")
    try:
        await run_once(orchestrator, report_type=report_type)
        print("Report generation complete!")
    finally:
        await orchestrator.close()


if __name__ == "__main__":
    asyncio.run(main())
