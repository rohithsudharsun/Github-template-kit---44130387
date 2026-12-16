"""Groq API operations kept separate from the Streamlit dashboard."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

try:
    import streamlit as st
except ImportError:
    st = None

from groq import Groq


BASE_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = BASE_DIR / "prompts"
VALID_CATEGORIES = {"Food", "Delivery", "Packaging", "Price", "Other"}


load_dotenv(BASE_DIR / ".env")


def get_groq_api_key() -> Optional[str]:
    """Read the key from Streamlit secrets or the local .env file."""
    if st is not None:
        try:
            key = st.secrets.get("GROQ_API_KEY")
            if key:
                return str(key).strip()
        except Exception:
            pass

    key = os.getenv("GROQ_API_KEY")
    return str(key).strip() if key else None


def _load_prompt(filename: str) -> str:
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing prompt file: {path}")
    return path.read_text(encoding="utf-8")


def _create_client(api_key: Optional[str] = None) -> Groq:
    key = api_key or get_groq_api_key()
    if not key:
        raise ValueError(
            "GROQ_API_KEY is not configured. Add it to .env or Streamlit secrets."
        )
    return Groq(api_key=key)


def _chat(prompt: str, api_key: Optional[str] = None, temperature: float = 0.2) -> str:
    """Send one focused prompt to Groq and return the model response."""
    client = _create_client(api_key)
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "system", "content": "Follow the prompt exactly. Be concise and accurate."},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=1024,
        reasoning_effort="low",
    )
    content = response.choices[0].message.content
    return content.strip() if content else ""


def classify_comment(comment: str, api_key: Optional[str] = None) -> str:
    """Classify one low-rating comment into a valid category."""
    clean_comment = comment.strip() if isinstance(comment, str) else ""
    if not clean_comment:
        return "Other"

    template = _load_prompt("root_cause_prompt.txt")
    prompt = template.replace("{comment}", clean_comment)

    try:
        result = _chat(prompt, api_key=api_key, temperature=0)
        category = result.strip().strip(". \n\t")
        if category not in VALID_CATEGORIES:
            raise ValueError(f"Invalid AI category returned: {result!r}")
        return category
    except Exception as exc:
        raise RuntimeError(f"Root-cause classification failed: {exc}") from exc


def generate_improvement_suggestions(
    restaurant: str,
    cuisine: str,
    average_food_rating: float,
    average_delivery_rating: float,
    root_causes: str,
    api_key: Optional[str] = None,
) -> str:
    """Create three practical improvements for one restaurant."""
    template = _load_prompt("improvement_prompt.txt")
    prompt = (
        template.replace("{restaurant}", restaurant)
        .replace("{cuisine}", cuisine)
        .replace("{food_rating}", f"{average_food_rating:.2f}")
        .replace("{delivery_rating}", f"{average_delivery_rating:.2f}")
        .replace("{root_causes}", root_causes or "No identified problems")
    )
    return _chat(prompt, api_key=api_key, temperature=0.3)


def generate_customer_reply(
    restaurant: str,
    rating_summary: str,
    comment: str,
    api_key: Optional[str] = None,
) -> str:
    """Create a polite, professional reply for one customer review."""
    template = _load_prompt("reply_prompt.txt")
    prompt = (
        template.replace("{restaurant}", restaurant)
        .replace("{rating_summary}", rating_summary)
        .replace("{comment}", comment)
    )
    return _chat(prompt, api_key=api_key, temperature=0.4)
