import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = os.getenv("LLM_MODEL", "deepseek-flash")

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    timeout=30,      # give up after 30 seconds instead of freezing the dashboard
    max_retries=1,
)


def ask_llm(prompt, system="You are an expert business analyst.", temperature=0.2):
    """Send a prompt to the AI and return its text reply."""
    response = client.chat.completions.create(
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
    response = client.chat.completions.create(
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