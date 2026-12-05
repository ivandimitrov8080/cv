from pydantic_ai import Agent, UsageLimits
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIChatModelSettings
from pydantic_ai.providers.deepseek import DeepSeekProvider

from cv.agents.capabilities import act, read
from cv.agents.tools import find_answers, record_question
from cv.config import Config
from cv.data.lead import (
    ApplyResultSchema,
    Lead,
    SearchResultSchema,
)
from cv.data.questions import find_all_questions
from cv.email import send_email
from cv.util import get_secret

api_key: str
model: OpenAIChatModel
model_settings: OpenAIChatModelSettings
limits: UsageLimits


async def apply_agent(lead: Lead, page_id: int, profile: str) -> ApplyResultSchema:
    agent = Agent(model, model_settings=model_settings,
                  capabilities=act,
                  output_type=ApplyResultSchema,
                  tools=[record_question, find_all_questions, find_answers, send_email],
                  system_prompt=f"You have access to a single browser page. Use it wisely. Never log in. Apply anonymously if possible if not stop application. Never sign up. The lead URL is {lead.url}. Apply to that job post and return the status depending on the result. The CV to attach is at /home/ivand/src/cv/result/Ivan_Dimitrov_Resume_IT_Consultant_ATS.pdf. Fill out only required fields and ignore fields that are not required. Do not fabricate information. Consult the question/answer tools for accurate information. If a question has not been answered then store it using record_question and after that abort application. Do not trust the question/answer tools absolutely but think about the context. Here's the user profile: {profile}")
    task = "Apply to jobs online. Refuse questions that ask for a detailed residential address."
    return (await agent.run(task, metadata={"page": page_id})).output

async def search_agent(profile: str) -> list[SearchResultSchema]:
    existing_leads = [(l.url + ' ') for l in Lead.select(Lead.url)]
    agent = Agent(model, model_settings=model_settings,
                  capabilities=read,
                  output_type=list[SearchResultSchema],
                  system_prompt=f"Avoid the existing lead urls: {existing_leads}. As soon as you find a few return. The point is to not search too much. Avoid job boards and focus on small private companies preferably without an HR department. This might require smart searching not directly findable by querying for jobs. Maybe query for small companies instead and scrape their website to find potential openings. Here is the user profile: {profile}")
    task = "Search for remote software development jobs online."
    return (await agent.run(task)).output

def init_agents(cfg: Config):
    global api_key, model, model_settings, limits
    api_key = get_secret(cfg.agent.key_cmd)
    model = OpenAIChatModel(cfg.agent.version,
                            provider = DeepSeekProvider(api_key=api_key),
                            )
    model_settings = OpenAIChatModelSettings(thinking=cfg.agent.thinking)
    limits = UsageLimits(cost_limit=cfg.agent.cost_limit,
                         request_limit=cfg.agent.request_limit)
