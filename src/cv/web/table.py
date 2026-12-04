from nicegui import run, ui
from peewee import BooleanField, ForeignKeyField, prefetch


def _backref(model, child) -> str:
    for f in child._meta.sorted_fields:
        if isinstance(f, ForeignKeyField) and f.rel_model is model and f.backref:
            return f.backref
    raise ValueError(f"{child.__name__}.{model.__name__} has no FK")


def table_for(
    model,
    *,
    related: dict[type, str] | None = None,
    editable: set[str] | None = None,
    limit: int = 500,
    hide: set[str] | None = None
) -> ui.table:
    fields = model._meta.sorted_fields
    pk = model._meta.primary_key.name
    links = [(name, child, attr) for child, attr in (related or {}).items()
             for name in [_backref(model, child)]]
    own = {f.name for f in fields} - {pk}
    bools = {f.name for f in fields if isinstance(f, BooleanField)}
    if editable is None:
        edit = list(links)
    else:
        unknown = set(editable) - own - {n for n, _, _ in links}
        if unknown:
            raise ValueError(f"not a column: {sorted(unknown)}")
        edit_own = sorted(own & set(editable))
        edit_rel = [l for l in links if l[0] in editable]
        edit = edit_own + [l[0] for l in edit_rel]

    def fetch() -> list[dict]:
        q = model.select().limit(limit)
        if related:
            q = prefetch(q, *(c.select() for c in related))

        rows = []
        for row in q:
            cells = {}
            for f in fields:
                v = row.__data__.get(f.name)
                if f.name in bools:
                    cells[f.name] = bool(v)
                else:
                    cells[f.name] = "" if v is None else str(v)
            for name, _, attr in links:
                cells[name] = "\n".join(
                    str(getattr(o, attr)) for o in getattr(row, name))
            rows.append(cells)
        return rows

    def delete(key) -> None:                     # NEW
        row = model.get_by_id(key)
        for name, child, _ in links:
            for k in list(getattr(row, name)):
                k.delete_instance()
        row.delete_instance()

    def store(name: str, key, text: str) -> None:
        if name in bools:
            (model.update(**{name: bool(text)})
                  .where(model._meta.primary_key == key).execute())
            return
        if name in own:
            (model.update(**{name: text or None})
                  .where(model._meta.primary_key == key)
                  .execute())
            return
        _, child, attr = next(l for l in links if l[0] == name)
        kids = list(getattr(model.get_by_id(key), name))
        for i, line in enumerate(text.split("\n") if text else []):
            if i < len(kids):
                (child.update(**{attr: line or None})
                      .where(child._meta.primary_key
                             == getattr(kids[i], child._meta.primary_key.name))
                      .execute())
            else:
                child.create(**{_fk(child, model).name: key, attr: line})

    table = ui.table(
        columns=[
            {"name": f.name,
             "label": f.name.replace("_", " ").title(),
             "field": f.name,
             "align": "left",
             "sortable": True}
            for f in fields if f.name not in hide if hide
        ] + [
            {"name": name,
             "label": name.replace("_", " ").title(),
             "field": name,
             "align": "left",
             "sortable": False}
            for name, _, _ in links
        ] + [
            {"name": "actions", "label": "", "field": "actions",
             "align": "right", "sortable": False}
        ],
        rows=[],
        row_key=pk,
    ).classes("w-full")
    table.props("wrap-cells")

    for name in edit:
        if name in bools:                                          # NEW
            table.add_slot(f"body-cell-{name}", f'''
                <q-td :props="props" class="text-center">
                  <q-checkbox v-model="props.row['{name}']" dense
                              @update:model-value="v => $parent.$emit('save-cell',
                                       props.row['{pk}'], '{name}', v)" />
                </q-td>
            ''')
            continue
        table.add_slot(f"body-cell-{name}", f'''
            <q-td :props="props">
              {{{{ props.value }}}}
              <q-popup-edit v-model="props.row['{name}']" v-slot="scope" auto-save
                            @save="v => $parent.$emit('save-cell',
                                     props.row['{pk}'], '{name}', v)">
                <q-input v-model="scope.value" type="textarea" autogrow
                         dense autofocus />
              </q-popup-edit>
            </q-td>
        ''')

    for name in bools - set(edit):                                 # NEW: read-only
        table.add_slot(f"body-cell-{name}", f'''
            <q-td :props="props" class="text-center">
              <q-icon size="sm"
                      :name="props.row['{name}'] ? 'check_box' : 'check_box_outline_blank'"
                      :color="props.row['{name}'] ? 'primary' : 'grey-5'" />
            </q-td>
        ''')

    async def on_save(e) -> None:
        key, name, value = e.args if isinstance(e.args, list) else e.args['args']
        await run.io_bound(store, name, key, value)
        await refresh()

    async def on_delete(e) -> None:
        key = e.args[0] if isinstance(e.args, list) else e.args
        await run.io_bound(delete, key)
        await refresh()

    with table.add_slot('body-cell-actions'):
        ui.button(icon='delete', color='negative').props('flat dense round') \
            .on('click', on_delete, js_handler=f'() => emit(props.row["{pk}"])')

    async def refresh():
        table.rows = await run.io_bound(fetch)
        table.update()

    if edit:
        table.on('save-cell', on_save)

    ui.timer(1.0, refresh, immediate=True)
    return table

def _fk(child, model) -> ForeignKeyField:
    for f in child._meta.sorted_fields:
        if isinstance(f, ForeignKeyField) and f.rel_model is model:
            return f
    raise ValueError(f"{child.__name__}.{model.__name__} has no FK")
