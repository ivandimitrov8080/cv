import asyncio

from nicegui import ui

from cv.actions import go_apply, go_search
from cv.data.lead import Comment, Lead, Tag
from cv.data.questions import Answer, Question
from cv.web.table import table_for


def action_button(label: str, action) -> ui.button:
    stop = asyncio.Event()
    state = {'running': False}
    btn = ui.button(label, on_click=lambda: click())

    async def click() -> None:
        if state['running']:
            stop.set()
            btn.text = f'{label}ing: finalizing'
            return
        state['running'] = True
        stop.clear()
        btn.text = f'{label}ing (cancel)'
        try:
            await action(stop)
        finally:
            state['running'] = False
            btn.text = label

    return btn

def topbar() -> None:
    with ui.header().classes('items-center'):
        ui.button('leads', on_click=lambda: ui.navigate.to("/leads"))
        ui.button('questions', on_click=lambda: ui.navigate.to("/questions"))
        ui.space()
        action_button("apply", go_apply)
        action_button("search", go_search)



def serve() -> None:
    @ui.page("/")
    def index():
        topbar()

    @ui.page("/leads")
    def leads():
        topbar()
        table_for(Lead, related={Comment: "value", Tag: "value"}, hide={"id"})

    @ui.page("/questions")
    def questions():
        topbar()
        table_for(Question, related={Answer: "text"}, hide={"id"}, editable={"answers", "rejected"})

    ui.run(title="leads", reload=False, show=False, port=6969, dark=True)
