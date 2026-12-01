
from asyncio import TaskGroup, run
from sys import argv

from cv.agents import apply_agent, init_agents, search_agent
from cv.config import Config, parse_config
from cv.data import init_db
from cv.data.lead import next_lead, save_leads, update_after_apply
from cv.web import serve

cfg: Config

def read_profile():
    with open("cv.typ") as f:
        return f.read()

def read_questions():
    with open("data/application-questions.org") as f:
        return f.read()

async def search():
    profile = read_profile()
    while True:
        result = await search_agent(profile)
        save_leads(result)

async def apply(id: int):
    profile = read_profile()
    while True:
        lead = next_lead()
        if not lead:
            break
        result = await apply_agent(lead, id, profile)
        update_after_apply(lead.url, result)

def setup():
    global cfg
    cfg = parse_config()
    init_agents(cfg)
    init_db(cfg)

async def go_apply() -> None:
    async with TaskGroup() as tg:
        for i in range(cfg.agent.threads):
            tg.create_task(apply(i))
    
async def go_search() -> None:
    async with TaskGroup() as tg:
        for _ in range(cfg.agent.threads):
            tg.create_task(search())


def main() -> None:
    setup()
    match argv[1]:
        case "apply":
            run(go_apply())
        case "app":
            serve()
        case _:
            run(go_search())
