"""config.py - how to securely authenticate and tells us where to connect + API keys
validating env vars at startup - ensures if any keys etc missing, 
no vague errors are given, and program stops immedeately, 
in the event that some vars are misconfigured -  done using pydantic"""

from pydantic_settings import BaseSettings
from pydantic import Field

class Config(BaseSettings):
    api_key: str = Field(..., alias="BINANCE_API_KEY", min_length=1)
    api_secret: str = Field(..., alias="BINANCE_API_SECRET", min_length=1)
    
    base_url: str = Field("https://testnet.binancefuture.com", alias="BINANCE_BASE_URL") #static endpoint

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}
    
    
#testing env
# if __name__ == "__main__":
#     try:
#         cfg = Config()
#         print(f"Config loaded successfully!")
#         print(f"Base URL: {cfg.base_url}")
#         print(f"API Key: {cfg.api_key[:5]}... (hidden for security)")
#     except Exception as e:
#         print(f"Config Error: {e}")