from fastapi import FastAPI, File, UploadFile, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from CanvasClass import CanvasQuiz
from canvasapi import Canvas
import pdfToText
import sort
import tempfile

app = FastAPI()

@app.post("/convert")
def convert(token: str, domain: str, id: str, file: UploadFile = File(...) ):
    with tempfile.NamedTemporaryFile(delete=False, suffix="") as tmp:
        tmp.write(file.file.read())
        tmp_path = tmp.name
    
    text = pdfToText.extract_text_from_pdf(tmp_path)
    questions = sort.split_questions(text)
    quiz_id = 0
    canvasQuizzes = []
    for block in questions:
        try:
            n, q, a = sort.sort_into_questions_and_answers(block)
            if n == "0" or not q or not a:
                continue
            if n == "1":
                quiz_id += 1
                quiz = CanvasQuiz(quiz_id, file.filename + " Quiz " + str(quiz_id))
                quiz.add_question(q, a, 0)
                canvasQuizzes.append(quiz)
            else:
                quiz.add_question(q, a, 0)
        except Exception:
            continue
    canvas = Canvas(domain, token)
    course = canvas.get_course(id)
    for quiz in canvasQuizzes:
        try:
            new_quiz = course.create_quiz(quiz.get_formatted())
            for q in quiz.questions:
                try:
                    new_quiz.create_question(**q)
                except Exception:
                    continue
        except Exception:
            continue
    
