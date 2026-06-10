from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from CanvasClass import CanvasQuiz
from canvasapi import Canvas
from collections import defaultdict
import pdfplumber
import sort
import tempfile
import re
import logging
import aiofiles
import os

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent
ANSWER_KEY_LINE = re.compile(r"^(\d+)\.\s*([A-Za-z])")

app = FastAPI()


def letter_to_index(letter: str) -> int:
    return ord(letter.upper()) - ord("A")


def pop_next_answer(answerkey: list[str], question_number: str) -> int:
    while answerkey:
        line = answerkey[0].strip()
        match = ANSWER_KEY_LINE.match(line)
        if not match:
            answerkey.pop(0)
            continue

        key_number, letter = match.group(1), match.group(2)
        answerkey.pop(0)

        if key_number != question_number:
            logging.warning(
                "Answer key entry '%s' does not match question %s",
                line,
                question_number,
            )

        index = letter_to_index(letter)
        if index < 0 or index > 4:
            raise ValueError(f"Invalid answer letter '{letter}' in answer key line: {line}")
        return index

    raise ValueError(
        f"Answer key exhausted before question {question_number} could be matched"
    )

@app.get("/")
def home():
    return FileResponse("index.html")

@app.post("/convert")
async def convert(
    token: Annotated[str, Form()],
    domain: Annotated[str, Form()],
    course_id: Annotated[str, Form()],
    file: Annotated[UploadFile, File(...)],
    ans: Annotated[UploadFile, File(...)],
):
    file_bytes = await file.read()
    try:
        text = await parse(file_bytes)
        questions = sort.split_questions("\n".join(text))

        ans_bytes = await ans.read()
        try:
            answerkey = await parse(ans_bytes)
        except Exception:
            logging.exception("Failed to parse answer key PDF")
            return JSONResponse(
                status_code=500,
                content={"success": False, "error": "Failed to parse answer key PDF."},
            )

        if not answerkey:
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": "Answer key PDF appears empty or unreadable.",
                },
            )

        quiz_id = 0
        canvas_quizzes = []
        quiz = None
        name = file.filename.split()
        if(name[0] == "Social"):
            name = "Social Science Focus Quiz #" 
        else:
            name = name[0] + "Focus Quiz #"
        quiz_basename = name

        for block in questions:
            try:
                n, q, a = sort.sort_into_questions_and_answers(block)
                if n == "0" or not q or not a:
                    continue

                if n == "1":
                    quiz_id += 1
                    quiz = CanvasQuiz(quiz_id, f"{quiz_basename + str(quiz_id)}")
                    canvas_quizzes.append(quiz)
                elif quiz is None:
                    logging.warning("Skipping question %s before the first quiz block", n)
                    continue

                try:
                    correct_index = pop_next_answer(answerkey, n)
                except ValueError as exc:
                    return JSONResponse(
                        status_code=500,
                        content={"success": False, "error": str(exc)},
                    )

                quiz.add_question(q, a, correct_index)
            except Exception:
                logging.exception("Failed to process question block")
                continue

        try:
            canvas = Canvas(domain, token)
            course = canvas.get_course(course_id)
        except Exception:
            logging.exception("Failed to connect to Canvas")
            return JSONResponse(status_code=500, content={"success": False, "error": "Canvas connection failed"})

        for quiz in course.get_quizzes():
            quiz.delete()
            
        quizzes_created = 0
        for quiz in canvas_quizzes:
            try:
                new_quiz = course.create_quiz(quiz.get_formatted())
                quizzes_created += 1
                for q in quiz.questions:
                    try:
                        new_quiz.create_question(**q)
                    except Exception:
                        logging.exception("Failed to create question on Canvas")
                        continue
                new_quiz.edit(quiz={"allowed_attempts": -1})
            except Exception:
                logging.exception("Failed to create quiz on Canvas")
                continue

        return JSONResponse(status_code=200, content={"success": True, "quizzes_parsed": len(canvas_quizzes), "quizzes_created": quizzes_created})
    
    finally:
        pass

async def parse(file_bytes: bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix="") as tmp:
        tmp_path = tmp.name
    try:
        async with aiofiles.open(tmp_path, "wb") as f:
            await f.write(file_bytes)

        text = ""
        with pdfplumber.open(tmp_path) as pdf:
            for page in pdf.pages:
                text += extract_text_below_rule_columns(page) + "\n"
        return [line for line in text.splitlines() if line.strip()]
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
def find_horizontal_rule(page):
    """Find the lowest full-width thin horizontal rule on a pdfplumber page."""
    rects = page.rects or []
    if not rects:
        return None

    bands = defaultdict(list)
    for rect in rects:
        height = rect["bottom"] - rect["top"]
        if height > 5:
            continue
        bands[round(rect["top"], 1)].append(rect)

    candidates = []
    for group in bands.values():
        x0 = min(r["x0"] for r in group)
        x1 = max(r["x1"] for r in group)
        if x1 - x0 < page.width * 0.75:
            continue
        candidates.append(
            {
                "bottom": max(r["bottom"] for r in group),
                "x0": x0,
                "x1": x1,
            }
        )

    if not candidates:
        return None
    return max(candidates, key=lambda c: c["bottom"])


def extract_text_below_rule_columns(page, column_split=None):
    """Extract left-then-right column text below the page horizontal rule."""
    rule = find_horizontal_rule(page)
    crop_top = (rule["bottom"] + 3) if rule else 0
    split_x = column_split if column_split is not None else page.width / 2

    parts = []
    for x0, x1 in ((0, split_x), (split_x, page.width)):
        region = page.crop((x0, crop_top, x1, page.height))
        text = region.extract_text()
        if text:
            parts.append(text)
    return "\n".join(parts)

app.mount("/", StaticFiles(directory=BASE_DIR), name="static")
