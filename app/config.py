from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    BOT_TOKEN: str
    WEBHOOK_URL: str
    WEBHOOK_PATH: str
    ADMIN_IDS: str = ""
    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/0"

    @property
    def admin_ids_list(self) -> List[int]:
        return [int(x.strip()) for x in self.ADMIN_IDS.split(",") if x.strip()]

    class Config:
        env_file = ".env"

settings = Settings()