from services.wiki_service import generate_key_search, search_wikipedia_text
from services.text_summarizer import summarize_long_text

def analyze_and_summarize(main_text: str, topic: str, level: str, goal: str):
    # 2) สร้าง keyword สำหรับ search
    key_search = generate_key_search(main_text)

    # 3) ยิง Wikipedia จาก keyword
    wiki_contents = []
    for keyword in key_search[:3]:
        try:
            wiki_text = search_wikipedia_text(keyword, max_chars=3000)
            if wiki_text:
                wiki_contents.append(f"[{keyword}]\n{wiki_text}")
        except Exception as e:
            print(f"Wikipedia error for '{keyword}': {e}")

    # 4) รวมข้อความ + config
    study_config = []
    if topic.strip():
        study_config.append(f"หัวข้อที่อยากเรียน: {topic.strip()}")
    if level.strip():
        study_config.append(f"ระดับผู้เรียน: {level.strip()}")
    if goal.strip():
        study_config.append(f"สิ่งที่ยังไม่เข้าใจ / อยากให้เน้น: {goal.strip()}")

    combined_context = main_text

    if wiki_contents:
        combined_context += "\n\nข้อมูลเพิ่มเติมจาก Wikipedia:\n\n" + "\n\n".join(wiki_contents)

    if study_config:
        combined_context = (
            "ข้อมูลสำหรับปรับการสรุป:\n"
            + "\n".join(study_config)
            + "\n\nเนื้อหาสำหรับสรุป:\n"
            + combined_context
        )

    # 5) สรุปเนื้อหา
    summary = summarize_long_text(combined_context)

    return {
        "key_search": key_search,
        "wiki_count": len(wiki_contents),
        "summary": summary
    }

