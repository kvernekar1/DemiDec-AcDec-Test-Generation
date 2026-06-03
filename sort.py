def split_questions(text):
    """Split text by question"""
    questions = []
    curr_question = []
    lines = text.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # Skip empty lines and page headers
        if not line or ("FOCUSED QUIZ" in line and "PAGE" in line):
            i += 1
            continue

        # If we find a question number, start a new question
        if line[0].isdigit() and "." in line[:3]:
            if curr_question:  # Save previous question if exists
                questions.append("\n".join(curr_question))
            curr_question = [line]
        elif curr_question:  # Add to current question
            # Check if this line is actually the start of a new question
            if line[0].isdigit() and "." in line[:3]:
                questions.append("\n".join(curr_question))
                curr_question = [line]
            else:
                curr_question.append(line)

        i += 1

    # Add the last question
    if curr_question:
        questions.append("\n".join(curr_question))

    return [q for q in questions if q.strip()]  # Filter out empty questions


def sort_into_questions_and_answers(text):
    """Sort text into questions and answers."""
    lines = text.split("\n")
    question_lines = []
    answers = []
    qNumber = "0"
    current_answer = None

    # First pass: find question number and collect question lines
    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Check for question number
        if line[0].isdigit() and "." in line[:3]:
            num_end = line.find(".")
            if num_end != -1:
                qNumber = line[:num_end]
                # Get the rest of the line as question text
                question_text = line[num_end + 1 :].strip()
                if question_text:
                    question_lines.append(question_text)
            continue

        # Check for answers
        if line[0] in "abcde" and "." in line[:2]:
            if current_answer is not None:
                # Save the previous answer
                answers.append(current_answer)
            # Start a new answer
            current_answer = line[2:].strip()
        elif current_answer is not None:
            # This is a continuation of the current answer
            current_answer += " " + line
        elif not any(line.startswith(c + ".") for c in "abcde"):
            # If we haven't found an answer yet, it's part of the question
            question_lines.append(line)

    # Add the last answer if exists
    if current_answer is not None:
        answers.append(current_answer)

    # Clean up the question text
    question_text = "\n".join(question_lines).strip()

    # Validate the question
    if not question_text or not answers:
        print(f"Warning: Invalid question format for question {qNumber}")
        print(f"Question text: {question_text}")
        print(f"Answers: {answers}")
        print(f"Original text:\n{text}")
        return "0", "", []

    return qNumber, question_text, answers
