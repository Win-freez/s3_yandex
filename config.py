from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).parent


class S3(BaseModel):
    KEY_ID: str
    SECRET_KEY: str
    URL: str
    BUCKET_NAME: str

class Settings(BaseSettings):
    s3: S3

    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_file=BASE_DIR / ".env",
        env_nested_delimiter="__",
        env_file_encoding="utf-8"
    )


settings = Settings()