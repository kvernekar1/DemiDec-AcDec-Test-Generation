def split_questions(text):
    questions = []
    curr_question = []
    lines = text.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if not line or ("FOCUSED QUIZ" in line and "PAGE" in line):
            i += 1
            continue

        if line[0].isdigit() and "." in line[:3]:
            if curr_question: 
                questions.append("\n".join(curr_question))
            curr_question = [line]
        elif curr_question:
            if line[0].isdigit() and "." in line[:3]:
                questions.append("\n".join(curr_question))
                curr_question = [line]
            else:
                curr_question.append(line)

        i += 1

    if curr_question:
        questions.append("\n".join(curr_question))

    return [q for q in questions if q.strip()]


def sort_into_questions_and_answers(text):
    lines = text.split("\n")
    question_lines = []
    answers = []
    qNumber = "0"
    current_answer = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line[0].isdigit() and "." in line[:3]:
            num_end = line.find(".")
            if num_end != -1:
                qNumber = line[:num_end]
                question_text = line[num_end + 1 :].strip()
                if question_text:
                    question_lines.append(question_text)
            continue

        if line[0] in "abcde" and "." in line[:2]:
            if current_answer is not None:
                answers.append(current_answer)
            current_answer = line[2:].strip()
        elif current_answer is not None:
            current_answer += " " + line
        elif not any(line.startswith(c + ".") for c in "abcde"):
            question_lines.append(line)

    if current_answer is not None:
        answers.append(current_answer)

    question_text = "\n".join(question_lines).strip()

    if not question_text or not answers:
        print(f"Warning: Invalid question format for question {qNumber}")
        print(f"Question text: {question_text}")
        print(f"Answers: {answers}")
        print(f"Original text:\n{text}")
        return "0", "", []

    return qNumber, question_text, answers
