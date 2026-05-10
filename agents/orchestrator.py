import re
import time
from agents.prompts import (
    SHORT_SUMMARY_PROMPT,
    SUMMARY_PROMPT,
    CONCEPT_MAP_PROMPT,
    TEACHING_PLAN_PROMPT,
    RESEARCH_PROMPT,
    REVISION_PROMPT,
    EMAIL_DRAFT_PROMPT,
)
from llm_backend import generate
from tools.slides import extract_slides
from tools.web_search import search_web


def safe_format(template: str, **kwargs) -> str:
    for key, value in kwargs.items():
        template = template.replace("{" + key + "}", str(value))
    return template


def strip_md(text: str) -> str:
    """Remove markdown bold/italic markers."""
    if not text:
        return text
    text = re.sub(r"\*\*+", "", text)
    text = re.sub(r"__+", "", text)
    text = re.sub(r"(?<!\w)\*(?!\s)", "", text)
    text = re.sub(r"(?<!\s)\*(?!\w)", "", text)
    return text.strip()


def clean_plan(text: str) -> str:
    text = strip_md(text)
    lines = text.split("\n")
    result = []
    recap_found = False
    recap_line_count = 0
    for line in lines:
        if "RECAP" in line.upper() and not recap_found:
            recap_found = True
        if recap_found:
            recap_line_count += 1
            if recap_line_count > 8:
                break
        result.append(line)
    return "\n".join(result).strip()


def run_pipeline(file_path: str, duration: int, audience: str, language: str,
                 recipient_email: str, recipient_name: str, sender_name: str) -> dict:
    result = {}

    slides = extract_slides(file_path)
    slides_text = "\n\n".join([f"[Slide {s['slide']}]\n{s['text']}" for s in slides])
    result["slides"] = slides

    short_summary = generate([{"role": "user", "content": safe_format(
        SHORT_SUMMARY_PROMPT, slides_text=slides_text)}])
    result["short_summary"] = strip_md(short_summary)

    full_summary = generate([{"role": "user", "content": safe_format(
        SUMMARY_PROMPT, slides_text=slides_text)}])
    result["summary"] = strip_md(full_summary)

    concept_map = generate([{"role": "user", "content": safe_format(
        CONCEPT_MAP_PROMPT, slides_text=slides_text)}])
    result["concept_map"] = strip_md(concept_map)

    plan = generate([{"role": "user", "content": safe_format(
        TEACHING_PLAN_PROMPT,
        slides_text=slides_text,
        duration=str(duration),
        audience=audience,
    )}])
    result["teaching_plan"] = strip_md(plan)

    try:
        queries_raw = generate([{"role": "user", "content": safe_format(
            RESEARCH_PROMPT, slides_text=slides_text)}])
        print(f"\n=== RAW LLM QUERIES ===\n{queries_raw}\n=======================\n")
        queries = [line.strip().lstrip("0123456789.). ") for line in queries_raw.strip().split("\n") if line.strip()]
        queries = [q for q in queries if len(q) > 5 and len(q) < 80][:3]
        print(f"Cleaned queries: {queries}")
        web_results = []
        for q in queries:
            try:
                hits = search_web(q, max_results=2)
                if hits:
                    web_results.extend(hits)
            except Exception as e:
                print(f"Skipping query '{q}': {e}")
        result["web_results"] = web_results
    except Exception as e:
        print(f"Web research step failed: {e}")
        result["web_results"] = []

    revised_plan_raw = generate([{"role": "user", "content": safe_format(
        REVISION_PROMPT,
        plan_text=plan,
        duration=str(duration),
        audience=audience,
    )}])
    result["revised_plan"] = clean_plan(revised_plan_raw)

    email_body = generate([{"role": "user", "content": safe_format(
        EMAIL_DRAFT_PROMPT,
        recipient_name=recipient_name,
        sender_name=sender_name,
        topic=short_summary,
    )}])
    result["email_body"] = strip_md(email_body)
    result["recipient_email"] = recipient_email
    result["recipient_name"] = recipient_name
    result["sender_name"] = sender_name
    result["duration"] = duration
    result["audience"] = audience
    result["language"] = language

    return result