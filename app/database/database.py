from motor.motor_asyncio import AsyncIOMotorClient  # type: ignore

from app.core.config import MONGO_DB_NAME, MONGO_URI

if not MONGO_URI:
    raise RuntimeError("MONGO_URI is missing.")

client = AsyncIOMotorClient(MONGO_URI)

# Database name is configurable (MONGO_DB_NAME). It defaults to the original
# "nextround" so that existing deployments keep their data.
db = client[MONGO_DB_NAME]
