from cv.data.questions import (
    Question,
    QuestionToolSchema,
    find_all_questions,
    find_questions_with_answers,
    to_tool_schema,
)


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

def record_question(text: str):
    Question.create(text=text)
