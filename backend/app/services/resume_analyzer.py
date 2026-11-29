from app.core.logger import logger
from app.schemas.resume_analysis import ResumeAnalysis
from app.services import llm_service
from app.services.prompts import resume_analysis_prompt


async def analyze_resume(resume_text: str):
    prompt = resume_analysis_prompt(resume_text)
    result = await llm_service.invoke_structured(ResumeAnalysis, prompt, purpose="resume_analysis")
    logger.info("Resume analysis completed.")
    return result
