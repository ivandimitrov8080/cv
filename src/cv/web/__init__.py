from nicegui import ui

from cv.actions import go_apply
from cv.data.lead import Comment, Lead, Tag
from cv.data.questions import Answer, Question
from cv.web.table import table_for


def topbar() -> None:
    with ui.header().classes('items-center'):
        ui.label('leads').classes('text-lg')
        ui.space()
        ui.button('Apply', on_click=go_apply)


def serve() -> None:
    @ui.page("/")
    def index():
        topbar()
        table_for(Lead, related={Comment: "value", Tag: "value"})

    @ui.page("/questions")
    def questions():
        table_for(Question, related={Answer: "text"})

    ui.run(title="leads", reload=False, show=False, port=6969)
