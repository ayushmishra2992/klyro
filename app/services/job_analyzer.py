from app.core.logger import logger
from app.schemas.job_analysis import JobAnalysis
from app.services import llm_service
from app.services.prompts import job_analysis_prompt


async def analyze_job_description(jd_text: str):
    prompt = job_analysis_prompt(jd_text)
    analysis = await llm_service.invoke_structured(JobAnalysis, prompt, purpose="job_analysis")
    logger.info("Job analyzed successfully.")
    return analysis
