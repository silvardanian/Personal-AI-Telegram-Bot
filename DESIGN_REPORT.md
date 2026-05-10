# Design Report — AI Teaching Assistant Telegram Bot

**Author:** Silva Vardanyan
**Course:** Natural Language Processing, AUA
**Date:** May 2026

---

## 1. Overview

This project implements a Telegram bot that converts lecture slides (PDF/PPTX) into a complete teaching package: a summary, a structured timed teaching plan, web resources, and a professional email with a PDF attachment delivered to a colleague.

The pipeline runs entirely on a local LLM (Ollama with `llama3.2:1b`), uses a simple finite-state design, and exposes four tools: slide parsing, web search, email sending, and PDF generation.

---

## 2. Architecture

    Telegram Bot API
         │
         ▼
    Session State (per-user dict in memory)
         │
         ▼
    Agent Orchestrator (agents/orchestrator.py)
         │
         ├── Slide Parser     (tools/slides.py)        — PyMuPDF + python-pptx
         ├── Local LLM        (llm_backend.py)         — Ollama via OpenAI API
         ├── Web Search       (tools/web_search.py)    — Wikipedia + DuckDuckGo
         ├── PDF Builder      (tools/pdf_builder.py)   — ReportLab
         └── Email Sender     (tools/email_sender.py)  — smtplib + Gmail

**Pipeline steps (in order):**
1. Extract slide text with page references
2. Generate a short summary (for Telegram preview)
3. Generate a detailed summary (for the PDF attachment)
4. Build a concept map (concepts + prerequisites)
5. Generate the teaching plan (objectives, timed plan, exercise, recap)
6. Run web research (3 queries → real article links)
7. Revise the plan (cleanup, enforce duration)
8. Draft a short professional email body
9. On `/send`: build PDF + send via SMTP

The flow is a simple state machine driven by `python-telegram-bot`'s `ConversationHandler`. No LangGraph, no LangChain — kept intentionally lightweight for clarity and debuggability.

---

## 3. Model Choice

**Model:** `llama3.2:1b` (1B parameters, ~1.3 GB)
**Runner:** Ollama (OpenAI-compatible API at `http://localhost:11434/v1`)
**Quantization:** Default Ollama Q4_K_M
**Context length:** 4096 tokens
**Command to run:** `ollama serve` (model auto-pulls on first use with `ollama pull llama3.2:1b`)

**Why this model:**
- Runs comfortably on a Mac (no GPU required)
- Fast enough for an interactive Telegram bot (~3-5 minutes for a full pipeline)
- Free and fully local — no API costs, no data leaving the machine
- Sufficient quality for structured English summarization and plan generation

**Trade-offs accepted:**
- Limited reasoning: occasionally repeats prompt instructions verbatim. Mitigated by few-shot examples and post-processing (`clean_plan`, `strip_md`).
- English-only reliability: tested briefly with Armenian and the model produced garbled output, so the language field is collected but the plan is generated in English.

---

## 4. Prompt Design

All prompts live in `agents/prompts.py`. Key design choices:

- **Anti-hallucination clauses.** Every content prompt explicitly says "use only information from the slides; do not invent participant counts, names, percentages." This was added after early runs invented statistics that were not in the source.
- **Structured output formats.** Teaching plans use a fixed `LEARNING OBJECTIVES / TIMED PLAN / EXERCISE / RECAP` structure so downstream parsing is reliable.
- **Few-shot example for emails.** The email prompt includes a complete example email so the model imitates the format instead of echoing the rules.
- **Explicit duration enforcement.** The plan and revision prompts repeat "the session is exactly N minutes" and instruct the model to fill the entire duration. Without this, the model defaulted to ~10 minutes regardless of input.
- **`safe_format` instead of `str.format`.** LLM outputs sometimes contain literal `{audience}` strings that crashed Python's formatter. A custom `safe_format` does targeted replacements only.

---

## 5. Tools

| Tool | File | Purpose |
|---|---|---|
| Slide parsing | tools/slides.py | Extracts text per page from PDF (PyMuPDF) and PPTX (python-pptx) |
| Web search | tools/web_search.py | Wikipedia API (primary) + DuckDuckGo HTML scrape (fallback). DuckDuckGo's official endpoint rate-limited every request, so Wikipedia became primary. |
| Email | tools/email_sender.py | smtplib over Gmail SMTP with App Password. Supports binary PDF attachments. |
| PDF builder | tools/pdf_builder.py | ReportLab generates a formatted PDF with title, audience, duration, summary, plan, and clickable links. |
| Logging/status | Built into bot.py (/status command) and print() logging | Shows file uploaded, current state, and pipeline errors. |

---

## 6. Limitations

- **Small model hallucination risk.** Even with anti-hallucination prompts, `llama3.2:1b` occasionally invents specifics. A larger model (e.g. `llama3.1:8b`) would reduce this but doesn't run as comfortably on consumer hardware.
- **No translation.** Output is English-only. Tested Armenian briefly — output quality was unusable.
- **DuckDuckGo rate limits.** Every direct call returned `202 Ratelimit`, even with delays. Wikipedia is now primary.
- **In-memory session state.** Sessions are lost on bot restart. Fine for a homework demo; production would use Redis or a small database.
- **Telegram message length.** Long teaching plans approached the 4096-character limit, so the full plan is delivered as a PDF attachment instead of inline messages.
- **No streaming.** The user waits silently for ~3-5 minutes during pipeline execution. A "Generating..." placeholder message is sent, but there are no incremental updates.

---

## 7. Evaluation

Three test cases were run against the working bot. All produced a valid teaching package PDF and a delivered email.

### Test 1 — Customer Lifetime Value lecture
- **Input:** examples/sample_slides.pdf (Customer Lifetime Value, Pareto/NBD + Gamma/Gamma)
- **Settings:** 60 min, undergraduate students
- **Result:** PDF generated. Summary correctly identified the Pareto/NBD and Gamma/Gamma models, transaction data preparation, and segmentation. Timed plan covered the full 60 minutes. Wikipedia links found for "Customer Lifetime Value", "Pareto Distribution", "Gamma Distribution".

### Test 2 — VR distractions / cognitive performance
- **Input:** Lecture slides on sustained attention and VR distraction (SART + Simon tasks)
- **Settings:** 15 min, professors
- **Result:** PDF generated. Summary captured the experimental design and findings. Timed plan was tight but fit 15 minutes. Email body referenced the actual topic (after fixing the email prompt with a few-shot example).

### Test 3 — Bad input file
- **Input:** A .docx uploaded via Telegram
- **Settings:** N/A
- **Result:** Bot replied "Only PDF and PPTX files are supported. Please try again." and returned to the file-waiting state without crashing.

---

## 8. What I would change with more time

- Swap `llama3.2:1b` for `llama3.1:8b` to reduce hallucination
- Add a translation pass using a dedicated translation model
- Persist sessions to disk so a bot restart does not lose state
- Stream LLM tokens to Telegram so the user sees progress instead of a 3-minute silence
- Add a proper retry/backoff layer for the web search instead of relying on Wikipedia as fallback