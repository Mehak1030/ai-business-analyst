import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = os.getenv("LLM_MODEL", "deepseek-flash")


def _clean(value):
    """Remove spaces, line breaks and stray quote marks (including curly ones) around a key."""
    if not value:
        return ""
    return str(value).strip().strip('"').strip("'").strip("\u201c\u201d\u2018\u2019").strip()


def _get_key():
    """Find the API key: Streamlit Secrets first (online), then .env / environment (laptop)."""
    try:
        import streamlit as st
        if "DEEPSEEK_API_KEY" in st.secrets:
            return _clean(st.secrets["DEEPSEEK_API_KEY"])
    except Exception:
        pass  # no secrets file on the laptop, that's fine
    return _clean(os.getenv("DEEPSEEK_API_KEY"))


def _client():
    """Build the client on every call, so a key changed in Secrets is picked up right away."""
    key = _get_key()
    if not key:
        raise RuntimeError("No DEEPSEEK_API_KEY found. Add it to .env (laptop) or Secrets (online).")
    return OpenAI(
        api_key=key,
        base_url="https://api.deepseek.com",
        timeout=30,      # give up after 30 seconds instead of freezing the dashboard
        max_retries=1,
    )


def key_hint():
    """Safe hint for checking which key is loaded, e.g. 'sk-...a1b2 (35 chars)'. Never shows the full key."""
    key = _get_key()
    if not key:
        return "no key found"
    return f"{key[:3]}...{key[-4:]} ({len(key)} chars)"


def ask_llm(prompt, system="You are an expert business analyst.", temperature=0.2):
    """Send a prompt to the AI and return its text reply."""
    response = _client().chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content


def ask_llm_with_image(prompt, image_base64, mime_type="image/jpeg"):
    """Send a prompt plus one image (base64) to the vision model and return its text reply."""
    response = _client().chat.completions.create(
        model=os.getenv("VISION_MODEL", MODEL),
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_base64}"}},
            ],
        }],
        temperature=0,
        timeout=90,  # reading a photo takes longer than a text answer
    )
    return response.choices[0].message.content
