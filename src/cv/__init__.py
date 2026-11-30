from datetime import datetime
import subprocess
from asyncio import TaskGroup, run
from sys import argv
from typing import Any

from peewee import IntegrityError
from pydantic_ai import Agent, RunContext, ToolDefinition
from pydantic_ai.capabilities import MCP, PrepareTools
from pydantic_ai.mcp import CallToolFunc, MCPToolset, ToolResult
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIChatModelSettings
from pydantic_ai.providers.deepseek import DeepSeekProvider

from cv.config import Config, parse_config
from cv.web import serve
from cv.data import db, init_db
from cv.data.lead import (
    ApplyResultSchema,
    Lead,
    LeadState,
    SearchResultSchema,
    save_leads,
    update_after_apply,
)

cfg: Config

api_key: str
model: OpenAIChatModel
model_settings: OpenAIChatModelSettings

def varName(p):
    for k, v in globals().items():
        if id(p) == id(v):
            return k

async def bridge_meta(
    ctx: RunContext[Any],
    call_tool: CallToolFunc,
    name: str,
    args: dict[str, Any],
) -> ToolResult:
    return await call_tool(name, args, metadata=dict(ctx.metadata or {}))

web4ai = MCP(local=MCPToolset("http://localhost:5353/mcp", process_tool_call=bridge_meta, id="web"), tool_prefix=True, id="web")

capabilities = [web4ai]

def next_lead() -> Lead | None:
    with db.atomic():
        lead = Lead.get(Lead.state == LeadState.NEW)
        Lead.update(state=LeadState.PROCESSING, updated=datetime.now()).where(Lead.url == lead.url).execute()
    return lead

def read_profile():
    with open("cv.typ") as f:
        return f.read()

def read_questions():
    with open("data/application-questions.org") as f:
        return f.read()


ACT = frozenset(f'web_{x}' for x in ('see', 'go', 'click', 'type_text'))
READ = frozenset(f'web_{x}' for x in ('fetch', 'search'))

async def browser_act(_: RunContext, tool_defs: list[ToolDefinition]) -> list[ToolDefinition]:
    return [td for td in tool_defs if td.name in ACT]

async def browser_read(_: RunContext, tool_defs: list[ToolDefinition]) -> list[ToolDefinition]:
    return [td for td in tool_defs if td.name in READ]

async def apply_jobs(id: int):
    l = next_lead()
    if not l:
        return
    agent = Agent(model, model_settings=model_settings,
                  capabilities=[web4ai, PrepareTools(browser_act)],
                  output_type=ApplyResultSchema,
                  system_prompt=f"You have access to a single browser page. Use it wisely. Never log in. Apply anonymously if possible if not stop application. Never sign up. Never click on links that open another tab, instead navigate to the href with the go tool. The lead URL is {l.url}. Apply to that job post and return the status depending on the result. The CV to attach is at /home/ivand/src/cv/result/Ivan_Dimitrov_Resume_IT_Consultant_ATS.pdf. Fill out only required fields and ignore fields that are not required. Do not fabricate information. Here's the user profile: {read_profile()}. Here's the Q/A info: {read_questions()}")
    task = "Apply to jobs online."
    lead: ApplyResultSchema = (await agent.run(task, metadata={"page": id})).output
    update_after_apply(lead, l.url)

async def search_jobs():
    existing_leads = [(l.url + ' ') for l in Lead.select(Lead.url)]
    agent = Agent(model, model_settings=model_settings,
                  capabilities=[web4ai, PrepareTools(browser_read)],
                  output_type=list[SearchResultSchema],
                  system_prompt=f"Avoid the existing lead urls: {existing_leads}. As soon as you find a few return. The point is to not search too much. Avoid job boards and focus on small private companies preferably without an HR department. This might require smart searching not directly findable by querying for jobs. Maybe query for small companies instead and scrape their website to find potential openings.")
    task = "Search for remote software development jobs online."
    leads: list[SearchResultSchema] = (await agent.run(task)).output
    try:
        save_leads(leads)
    except IntegrityError as e:
        print(e)

async def search():
    while True:
        await search_jobs()

async def apply(id: int):
    while True:
        await apply_jobs(id)

def setup():
    global cfg, api_key, model, model_settings
    cfg = parse_config()
    api_key = subprocess.check_output(cfg.agent.key_cmd.split(" ")).decode("ascii").strip()
    model = OpenAIChatModel(cfg.agent.version,
                            provider = DeepSeekProvider(api_key=api_key),
                            )
    model_settings = OpenAIChatModelSettings(thinking=cfg.agent.thinking)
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
