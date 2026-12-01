from nicegui import run, ui
from peewee import prefetch

from cv.data.lead import Comment, Lead, Tag


def snapshot() -> list[dict]:
    return [{
        "url": l.url,
        "title": l.title,
        "state": l.state,
        "created_at": l.created_at.strftime("%Y-%m-%d %H:%M"),
        "updated_at": l.updated_at.strftime("%Y-%m-%d %H:%M"),
        "tags": " ".join(t.value for t in l.tags),
        "comments": "\n".join(c.value for c in l.comments),   # join here, not in HTML
    } for l in prefetch(
        Lead.select().order_by(Lead.updated_at.desc()),
        Comment.select(), Tag.select(),
    )]


COLUMNS = [
    {"name": "title",    "label": "Title",    "field": "title",    "align": "left", "sortable": True},
    {"name": "state",    "label": "State",    "field": "state",    "align": "left"},
    {"name": "created_at",  "label": "Created",  "field": "created_at",  "align": "left", "sortable": True},
    {"name": "updated_at",  "label": "Updated",  "field": "updated_at",  "align": "left", "sortable": True},
    {"name": "tags",     "label": "Tags",     "field": "tags",     "align": "left"},
    {"name": "comments", "label": "Comments", "field": "comments", "align": "left"},
    {"name": "url",      "label": "URL",      "field": "url",      "align": "left"},
]


def serve() -> None:
    @ui.page("/")
    def index():
        table = ui.table(columns=COLUMNS, rows=[], row_key="url").classes("w-full")
        table.props("wrap-cells")          # only prop needed; "\n" renders as lines

        async def tick():
            table.rows = await run.io_bound(snapshot)
            table.update()

        ui.timer(1.0, tick, immediate=True)

    ui.run(title="leads", reload=False, show=False, port=6969)
