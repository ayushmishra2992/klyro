from app.schemas.recommendation import Recommendation
from app.services import llm_service
from app.services.prompts import recommendations_prompt


async def generate_recommendations(missing_skills: list[str]):
    if not missing_skills:
        return Recommendation(
            learning_roadmap=[], priority=[], project_suggestions=[], courses=[]
        )

    prompt = recommendations_prompt(missing_skills)
    return await llm_service.invoke_structured(Recommendation, prompt, purpose="recommendations")
