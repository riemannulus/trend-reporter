# Blockchain Trend Reporter

블록체인 엔지니어를 위한 **기술 중심** 트렌드 리포터 서비스입니다.

최신 논문, 프로토콜 업데이트, 기술 블로그를 자동 수집하고 **Gemini 3**로 분석하여 Telegram/Slack으로 전송합니다.

## Features

- **2단계 AI 분석**: Gemini 3 Flash (병렬 빠른 분석) → Gemini 3 Pro (심층 리포트)
- **트렌드 비교**: 이전 7일 데이터와 비교하여 변화 추적 및 인사이트 제공
- **필독 아티클**: 중요도 높은 콘텐츠는 별도 링크 섹션으로 제공
- **다양한 소스**: arXiv, GitHub Releases, 기술 블로그 RSS

## Quick Start

### 1. Install

```bash
pip install -e ".[dev]"
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Test Connection

```bash
python scripts/test_telegram.py
python scripts/test_gemini.py
```

### 4. Run

```bash
# Run once
python scripts/run_once.py

# Run scheduler (daemon)
python -m src.main
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GEMINI_API_KEY` | Google Gemini API key | Yes |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token | Yes |
| `TELEGRAM_CHAT_ID` | Telegram chat ID | Yes |
| `SLACK_WEBHOOK_URL` | Slack webhook URL | No |
| `SQLITE_DB_PATH` | SQLite database path | No (default: data/collector.db) |
| `TIMEZONE` | Timezone for scheduling | No (default: Asia/Seoul) |

### Sources Configuration

Edit `config/sources.yaml` to configure RSS feeds and GitHub repos to monitor.

## Development

### Run Tests

```bash
pytest
```

### Run Tests with Coverage

```bash
pytest --cov=src --cov-report=html
```

## Architecture

```
Scheduler (cron: 09:00, 18:00 KST)
    ↓
Collectors (arXiv, GitHub, RSS)
    ↓
Deduplicator & Filter (SQLite)
    ↓
Stage 1: Gemini 3 Flash (parallel analysis)
    ↓
Trend Comparator (7-day history)
    ↓
Stage 2: Gemini 3 Pro (insight report)
    ↓
Reporters (Telegram, Slack)
```

## Project Structure

```
trend-reporter/
├── src/
│   ├── collectors/      # Data collectors (arXiv, GitHub, RSS)
│   ├── analyzer/        # Gemini 3 Flash/Pro analyzers
│   ├── trend/           # Trend comparison & keyword tracking
│   ├── reporters/       # Telegram/Slack reporters
│   ├── database/        # SQLite models & repository
│   ├── utils/           # Config, logging, rate limiting
│   ├── main.py          # Orchestrator
│   └── scheduler.py     # APScheduler setup
├── config/              # YAML configurations
├── tests/               # Test suite (170 tests, 91% coverage)
├── scripts/             # CLI utilities
└── data/                # SQLite database
```

## License

MIT
