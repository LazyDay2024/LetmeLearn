import requests
from ai import ask_ai
from utils.json_helpers import extract_json_from_text

def generate_key_search(raw_text: str):
    cleaned_text = raw_text.strip()
    if len(cleaned_text) > 4000:
        cleaned_text = cleaned_text[:4000]

    prompt = f"""
You are an AI assistant that helps students study.

Your task:
1. Fix unclear OCR text if needed
2. Understand the main topic
3. Generate short search keywords for Wikipedia

Rules:
- Reply in JSON only
- Use simple keyword/topic phrases
- Maximum 5 keywords
- Keywords should be suitable for Wikipedia search
- If the content is Thai, you may return Thai or English keywords depending on what is best for searching

Format:
{{
  "key_search": ["keyword1", "keyword2", "keyword3"]
}}

Text:
{cleaned_text}
"""
    ai_response = ask_ai(prompt)
    try:
        parsed = extract_json_from_text(ai_response)
        return parsed.get("key_search", [])
    except:
        return []


def search_wikipedia_text(title: str, max_chars: int = 3000):
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "prop": "extracts",
        "titles": title,
        "explaintext": 1,
        "redirects": 1
    }
    headers = {
        "User-Agent": "LetMeLearnBot/1.0 (Ryu educational project)"
    }
    response = requests.get(url, params=params, headers=headers, timeout=15)
    response.raise_for_status()

    data = response.json()
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))

    text = page.get("extract", "").strip()

    if not text:
        return None

    return text[:max_chars]
