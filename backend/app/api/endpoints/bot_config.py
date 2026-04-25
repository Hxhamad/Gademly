import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/bot-config", tags=["BotConfig"])

class BotConfigUpdate(BaseModel):
    ai_provider: str
    llm_api_url: str
    llm_api_key: str
    llm_model: str
    username: str = ""
    password: str = ""

@router.post("/")
async def update_bot_config(config: BotConfigUpdate):
    try:
        secrets_path = os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "lib", "bot_engine", "config", "secrets.py"
        )
        if not os.path.exists(secrets_path):
            raise HTTPException(status_code=404, detail="secrets.py not found. Is bot engine installed?")
            
        with open(secrets_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        import re
        
        # Enable AI
        content = re.sub(r'use_AI\s*=\s*(False|True)', 'use_AI = True', content)
        
        if config.username:
            content = re.sub(r'username\s*=\s*".*?"', f'username = "{config.username}"', content)
        if config.password:
            content = re.sub(r'password\s*=\s*".*?"', f'password = "{config.password}"', content)
            
        content = re.sub(r'ai_provider\s*=\s*".*?"', f'ai_provider = "{config.ai_provider}"', content)
        content = re.sub(r'llm_api_url\s*=\s*".*?"', f'llm_api_url = "{config.llm_api_url}"', content)
        content = re.sub(r'llm_api_key\s*=\s*".*?"', f'llm_api_key = "{config.llm_api_key}"', content)
        content = re.sub(r'llm_model\s*=\s*".*?"', f'llm_model = "{config.llm_model}"', content)
        content = re.sub(r'llm_spec\s*=\s*".*?"', f'llm_spec = "openai"', content)
        
        with open(secrets_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        return {"status": "success", "message": "Bot configuration updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
