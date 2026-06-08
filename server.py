from typing import Annotated, Optional

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from CanvasClass import CanvasQuiz
from canvasapi import Canvas
import pdfToText
import pdfplumber
import sort
import tempfile
import re
import logging
import aiofiles
import os

logging.basicConfig(level=logging.INFO)

app = FastAPI()


@app.post("/convert")
async def convert(token: str, domain: str, course_id: str, file: Annotated[UploadFile, File(...)], ans: Annotated[UploadFile, File(...)]):
    file_bytes = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix="") as tmp:
        tmp_path = tmp.name
    try:
        async with aiofiles.open(tmp_path, "wb") as f:
            await f.write(file_bytes)

        text = pdfToText.extract_text_from_pdf(tmp_path)
        questions = sort.split_questions(text)

        answerkey = []
        if ans is not None:
            ans_bytes = await ans.read()
            try:
                answerkey = await answerKey(ans_bytes)
            except Exception:
                logging.exception("Failed to parse answer key PDF")
        else:
            return JSONResponse(status_code=500, content={"success": False, "error": "Please put the corresponding answer PDF."})
        quiz_id = 0
        canvas_quizzes = []
        for block in questions:
            try:
                n, q, a = sort.sort_into_questions_and_answers(block)
                if n == "0" or not q or not a:
                    continue
                if n == "1":
                    quiz_id += 1
                    while answerkey and not re.search(r"(\d+)\.\s*([A-Z])", answerkey[0]):
                        answerkey.pop(0)
                    ans = 0
                    if answerkey:
                        m = re.search(r"(\d+)\.\s*([A-Z])", answerkey[0])
                        if m:
                            ans = ord(m.group(2)) - 65
                    quiz = CanvasQuiz(quiz_id, file.filename + " Quiz " + str(quiz_id))
                    quiz.add_question(q, a, ans)
                    canvas_quizzes.append(quiz)
                else:
                    quiz.add_question(q, a, 0)
            except Exception:
                logging.exception("Failed to process question block")
                continue

        try:
            canvas = Canvas(domain, token)
            course = canvas.get_course(course_id)
        except Exception:
            logging.exception("Failed to connect to Canvas")
            return JSONResponse(status_code=500, content={"success": False, "error": "Canvas connection failed"})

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
            except Exception:
                logging.exception("Failed to create quiz on Canvas")
                continue

        return JSONResponse(status_code=200, content={"success": True, "quizzes_parsed": len(canvas_quizzes), "quizzes_created": quizzes_created})
    
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


async def answerKey(file_bytes: bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix="") as tmp:
        tmp_path = tmp.name
    try:
        async with aiofiles.open(tmp_path, "wb") as f:
            await f.write(file_bytes)

        text = ""
        with pdfplumber.open(tmp_path) as pdf:
            for page in pdf.pages:
                line = page.rects[0] if getattr(page, "rects", None) else {"bottom": 0}
                bottom = line.get("bottom", 0) if isinstance(line, dict) else 0
                page1 = page.crop((0, bottom, page.width / 2, page.height))
                page2 = page.crop((page.width / 2, bottom, page.width, page.height))
                text += (page1.extract_text() or "") + "\n"
                text += (page2.extract_text() or "") + "\n"
        return text.splitlines()
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
