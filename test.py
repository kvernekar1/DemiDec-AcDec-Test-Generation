from fastapi import FastAPI, File, UploadFile, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from CanvasClass import CanvasQuiz
from canvasapi import Canvas
import pdfToText
import pdfplumber
import sort
import tempfile


def answerKey(file: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(delete=False, suffix="") as tmp:
        tmp.write(file.read())
        tmp_path = tmp.name
    text = ""
    with pdfplumber.open(tmp_path) as pdf:
        for page in pdf.pages:
            line = page.rects[0]
            page1 = page.crop((0, line["bottom"], page.width/2, page.height))
            page2 = page.crop((page.width/2, line["bottom"], page.width, page.height))
            text += page1.extract_text() + "\n"
            text += page2.extract_text() + "\n"
    return text

with open("Social Science Focused Quizzes 1-40 Answer Guides.pdf", "rb") as file:
    answerKey(file)