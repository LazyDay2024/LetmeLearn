from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
import os
import shutil
import uuid
import json
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel

from ocr_service import extract_text_from_image_file
from services.text_summarizer import summarize_long_text
from services.pdf_service import process_pdf
from services.wiki_service import search_wikipedia_text
from services.study_service import analyze_and_summarize
from utils.json_helpers import extract_json_from_text
from ai import ask_ai

class QuizRequest(BaseModel):
    summary: str
    number_of_questions: int
    topic: str = ""
    level: str = ""
    goal: str = ""

class WikiSearchRequest(BaseModel):
    key_search: list[str]


app = FastAPI()

# Revalidate every time so a Render deploy never serves stale CSS/JS from browser cache.
@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache"
    return response

UPLOAD_PDF = "pdfuploads"
UPLOAD_IMG = "imageuploads"
UPLOAD_TEXT = "textuploads"

os.makedirs(UPLOAD_PDF, exist_ok=True)
os.makedirs(UPLOAD_IMG, exist_ok=True)
os.makedirs(UPLOAD_TEXT, exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

# =========================
# Routes
# =========================

@app.get("/")
def home():
    file_path = os.path.join(os.path.dirname(__file__), "index.html")
    return FileResponse(file_path)

@app.get("/result")
def result_page():
    return FileResponse("result.html")

@app.get("/quiz")
def quiz_page():
    file_path = os.path.join(os.path.dirname(__file__), "quiz.html")
    return FileResponse(file_path)

@app.post("/ocr")
async def ocr(file: UploadFile = File(...)):
    content = await file.read()
    text = extract_text_from_image_file(content)
    return {
        "filename": file.filename,
        "text": text
    }

@app.post("/submit")
async def submit_data(
    data_type: str = Form(...),
    text_content: str = Form(""),
    topic: str = Form(""),
    level: str = Form(""),
    goal: str = Form(""),
    file: UploadFile = File(None)
):
    # -------------------------
    # 1) รับ text หลักจากแต่ละประเภท
    # -------------------------
    if data_type == "text":
        filename = str(uuid.uuid4()) + ".txt"
        save_path = os.path.join(UPLOAD_TEXT, filename)

        with open(save_path, "w", encoding="utf-8") as f:
            f.write(text_content)

        main_text = (text_content or "").strip()
        if len(main_text) > 20000:
            main_text = main_text[:20000]

        extra_info = {
            "type": "text",
            "saved_to": save_path
        }

    elif data_type == "image":
        if file is None:
            return {"error": "No image file uploaded"}

        filename = str(uuid.uuid4()) + "_" + file.filename
        save_path = os.path.join(UPLOAD_IMG, filename)

        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        with open(save_path, "rb") as f:
            extracted_text = extract_text_from_image_file(f.read())

        main_text = extracted_text
        extra_info = {
            "type": "image",
            "filename": filename,
            "extracted_text": extracted_text
        }

    elif data_type == "pdf":
        if file is None:
            return {"error": "No pdf file uploaded"}

        filename = str(uuid.uuid4()) + "_" + file.filename
        save_path = os.path.join(UPLOAD_PDF, filename)

        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        result = process_pdf(save_path)
        pdf_text = result["text"]

        if result["mode"] == "unsupported_scanned_pdf":
            return {"error": "PDF แบบสแกนยังไม่รองรับในเวอร์ชันนี้"}

        main_text = pdf_text
        extra_info = {
            "type": "pdf",
            "filename": filename,
            "pdf_mode": result["mode"],
            "text_length": len(pdf_text)
        }

    else:
        return {"error": "Invalid data type"}

    # -------------------------
    # 2) วิเคราะห์เนื้อหาและค้นหาข้อมูลเพิ่มเติม
    # -------------------------
    try:
        analysis_result = analyze_and_summarize(main_text, topic, level, goal)
    except ValueError as e:
        return JSONResponse(
            status_code=429,
            content={"error": str(e)}
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": "AI summary failed", "details": str(e)}
        )

    # -------------------------
    # 3) ส่งผลกลับ
    # -------------------------
    return {
        **extra_info,
        "key_search": analysis_result["key_search"],
        "wiki_count": analysis_result["wiki_count"],
        "summary": analysis_result["summary"],
        "topic": topic,
        "level": level,
        "goal": goal
    }


@app.post("/wiki_search")
async def wiki_search(data: WikiSearchRequest):
    key_search = data.key_search
    results = []

    for keyword in key_search[:3]:
        try:
            wiki_text = search_wikipedia_text(keyword, max_chars=3000)

            if wiki_text:
                results.append({
                    "keyword": keyword,
                    "content": wiki_text
                })
            else:
                results.append({
                    "keyword": keyword,
                    "content": None
                })

        except Exception as e:
            results.append({
                "keyword": keyword,
                "content": None,
                "error": str(e)
            })

    return {
        "results": results
    }


@app.post("/generate_quiz")
async def generate_quiz(data: QuizRequest):
    summary = data.summary
    number_of_questions = data.number_of_questions
    topic = data.topic
    level = data.level
    goal = data.goal

    extra_context = []
    if topic.strip():
        extra_context.append(f"หัวข้อที่อยากเรียน: {topic.strip()}")
    if level.strip():
        extra_context.append(f"ระดับผู้เรียน: {level.strip()}")
    if goal.strip():
        extra_context.append(f"สิ่งที่ยังไม่เข้าใจ / อยากให้เน้น: {goal.strip()}")

    extra_context_text = ""
    if extra_context:
        extra_context_text = "\n".join(extra_context) + "\n\n"

    prompt = f"""
You are an AI assistant that creates multiple choice questions for students based on the provided summary.

Generate {number_of_questions} multiple choice questions.

Rules for question generation:
- Reply only with JSON in the specified format
- Do not include any explanations or text outside of the JSON structure
- Reply in Thai language only
- Each question has 4 answer choices
- Only one correct answer per question
- Adjust difficulty to match the learner level if provided
- Focus on the requested topic and goal if provided

Format JSON:
{{
  "questions": [
    {{
      "question": "question 1",
      "choices": ["choice1", "choice2", "choice3", "choice4"],
      "answer": "correct choice"
    }}
  ]
}}

ข้อมูลเพิ่มเติม:
{extra_context_text}สรุปเนื้อหา:
{summary}
"""

    ai_response = ask_ai(prompt)

    try:
        quiz_json = extract_json_from_text(ai_response)
        return {
            "questions": quiz_json.get("questions", [])
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": "Quiz JSON parse failed", "details": str(e)}
        )