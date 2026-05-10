import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "http://localhost:8000/v1"),
    api_key="not-needed",
)

MODEL_NAME = os.getenv("LLM_MODEL_NAME", "local-model")


def generate(messages: list[dict], temperature: float = 0.7, max_tokens: int = 512) -> str:
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content