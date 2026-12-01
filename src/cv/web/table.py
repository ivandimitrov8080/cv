from nicegui import run, ui
from peewee import ForeignKeyField, prefetch


def _backref(model, child) -> str:
    for f in child._meta.sorted_fields:
        if isinstance(f, ForeignKeyField) and f.rel_model is model and f.backref:
            return f.backref
    raise ValueError(f"{child.__name__}.{model.__name__} has no FK")


def table_for(
    model,
    *,
    related: dict[type, str] | None = None,   # {Comment: "value", Tag: "value"}
    limit: int = 500,
) -> ui.table:
    fields = model._meta.sorted_fields
    links = [(name, attr) for child, attr in (related or {}).items()
             for name in [_backref(model, child)]]

    def fetch() -> list[dict]:
        q = model.select().limit(limit)
        if related:
            q = prefetch(q, *(c.select() for c in related))

        rows = []
        for row in q:
            cells = {}
            for f in fields:
                v = row.__data__.get(f.name)
                cells[f.name] = "" if v is None else str(v)
            for name, attr in links:
                cells[name] = "\n".join(
                    str(getattr(o, attr)) for o in getattr(row, name))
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
        ] + [
            {"name": name,
             "label": name.replace("_", " ").title(),
             "field": name,
             "align": "left",
             "sortable": False}
            for name, _ in links
        ],
        rows=[],
        row_key=model._meta.primary_key.name,
    ).classes("w-full")
    table.props("wrap-cells")

    async def refresh():
        table.rows = await run.io_bound(fetch)
        table.update()

    ui.timer(1.0, refresh, immediate=True)
    return table
