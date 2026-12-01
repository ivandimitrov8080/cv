from nicegui import ui

from cv.data.lead import Comment, Lead, Tag
from cv.web.table import table_for


def snapshot() -> list[dict]:
    return []

def serve() -> None:
    @ui.page("/")
    def index():
        table_for(Lead, related={Comment: "value", Tag: "value"})
    ui.run(title="leads", reload=False, show=False, port=6969)
