# AI Teaching Assistant Telegram Bot

A Telegram bot that converts lecture slides (PDF/PPTX) into a complete teaching package: summary, concept map, timed teaching plan, web resources, and a professional email delivered as a PDF attachment.

## Architecture

```
Telegram Bot → Session State → Agent Orchestrator
                                    ├── Slide Parser (tools/slides.py)
                                    ├── Web Search (tools/web_search.py)
                                    ├── Email Sender (tools/email_sender.py)
                                    ├── PDF Builder (tools/pdf_builder.py)
                                    └── Local LLM (llm_backend.py)
```

## Local LLM Setup

Uses Ollama with llama3.2:1b (1B params, ~1.3GB).

```bash
# Install Ollama from https://ollama.com
ollama pull llama3.2:1b
ollama serve
```

The model runs at `http://localhost:11434/v1` (OpenAI-compatible API).

## Setup

1. Clone this repo
2. Create a virtual environment: `python -m venv venv && source venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and fill in your values:
   - `TELEGRAM_BOT_TOKEN` — from @BotFather
   - `EMAIL_SENDER` and `EMAIL_PASSWORD` — Gmail address + Gmail App Password
5. Make sure Ollama is running: `ollama serve`
6. Run the bot: `python bot.py`

## Commands

- `/start` — welcome message
- `/help` — usage instructions
- `/plan` — upload slides and create a teaching plan
- `/research` — view web resources for the current plan
- `/status` — see current session state
- `/send` — email the PDF teaching plan

## Limitations

- Only PDF and PPTX files supported
- Local LLM (1B params) — limited reasoning, English only
- Email requires a Gmail App Password (not your normal password)
- Web search uses Wikipedia + curated reference URLs (Google Scholar, GitHub, arXiv)