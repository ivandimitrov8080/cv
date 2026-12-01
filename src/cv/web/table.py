from nicegui import run, ui
from cv.data import BaseModel


def table_for(model: type[BaseModel], *, limit: int = 500) -> ui.table:
    fields = model._meta.sorted_fields

    def fetch() -> list[dict]:
        rows = []
        for row in model.select().limit(limit):
            cells = {}
            for f in fields:
                v = row.__data__.get(f.name)
                cells[f.name] = "" if v is None else str(v)
            rows.append(cells)
        return rows

    table = ui.table(
        columns=[
            {"name": f.name,
             "label": f.name.replace("_", " ").title(),
             "field": f.name,
             "align": "left",
             "sortable": True}
            for f in fields
        ],
        rows=[],
        row_key=str(model._meta.primary_key),
    ).classes("w-full")
    table.props("wrap-cells")

    async def refresh():
        table.rows = await run.io_bound(fetch)
        table.update()

    ui.timer(1.0, refresh, immediate=True)
    return table
