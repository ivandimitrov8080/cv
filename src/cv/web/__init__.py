from nicegui import ui

from cv.data.lead import Comment, Lead, Tag
from cv.data.questions import Answer, Question
from cv.web.table import table_for


def snapshot() -> list[dict]:
    return []

def serve() -> None:
    @ui.page("/")
    def index():
        table_for(Lead, related={Comment: "value", Tag: "value"})

    @ui.page("/questions")
    def questions():
        table_for(Question, related={Answer: "text"})

    ui.run(title="leads", reload=False, show=False, port=6969)
