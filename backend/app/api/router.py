from fastapi import APIRouter
from app.api.endpoints import auth, profiles, blueprints, applications, linkedin, bot_config

api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router)
api_router.include_router(profiles.router)
api_router.include_router(blueprints.router)
api_router.include_router(applications.router)
api_router.include_router(linkedin.router)
api_router.include_router(bot_config.router)
