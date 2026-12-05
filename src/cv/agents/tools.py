from cv.data.questions import (
    Question,
    QuestionToolSchema,
    find_all_questions,
    find_questions_with_answers,
    to_tool_schema,
)
from cv.email import send_email


def read_all_questions(question: str) -> list[QuestionToolSchema]:
    """
    Find all questions matching question. Some may not have answers.
    Args:
      question: The question to query against.
    """
    qs = find_all_questions(question)
    return list(map(to_tool_schema, qs))

def find_answers(question: str) -> list[QuestionToolSchema]:
    """
    Find questions with answers matching question.
    Args:
      question: The question to query against.
    """
    qs = find_questions_with_answers(question)
    return list(map(to_tool_schema, qs))

def send_application_email(position: str, company: str, to: str) -> str:
    """
    Send a job application email.
    Args:
      position: The job posting position.
      company: The company the email is going to.
      to: The email address to receive the application.
    """
    send_email(position, company, to)
    return "ok"

def record_question(text: str):
    Question.create(text=text)
