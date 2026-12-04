from asyncio import TaskGroup

from anyio import Event

from cv.agents import apply_agent, search_agent
from cv.config import Config
from cv.data.lead import next_lead, save_leads, update_after_apply

threads: int = 1

def read_profile():
    with open("cv.typ") as f:
        return f.read()

async def search(stop: Event):
    profile = read_profile()
    while not stop.is_set():
        result = await search_agent(profile)
        save_leads(result)

async def apply(id: int, stop: Event):
    profile = read_profile()
    while not stop.is_set():
        lead = next_lead()
        if not lead:
            break
        result = await apply_agent(lead, id, profile)
        update_after_apply(lead.url, result)


async def go_apply(stop: Event) -> None:
    async with TaskGroup() as tg:
        for i in range(threads):
            tg.create_task(apply(i, stop))

async def go_search(stop: Event) -> None:
    async with TaskGroup() as tg:
        for _ in range(threads):
            tg.create_task(search(stop))

def init_actions(cfg: Config):
    global threads
    threads = cfg.agent.threads

