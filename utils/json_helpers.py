import json
import re

def extract_json_from_text(text: str):
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("ไม่พบ JSON")

    json_str = text[start:end + 1]

    # ลบ code block
    json_str = json_str.replace("```json", "").replace("```", "")

    # แก้ปัญหา } { -> },{ 
    json_str = re.sub(r"}\s*{", "},{", json_str)

    return json.loads(json_str)
