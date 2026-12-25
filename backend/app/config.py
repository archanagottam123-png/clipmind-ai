from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_prefix='CLIPMIND_', extra='ignore')

    database_url: str = 'sqlite:///./clipmind.db'
    storage_root: Path = Path(__file__).resolve().parents[2] / 'storage'
    llm_provider: str = 'openai'
    llm_model: str = 'gpt-4o-mini'
    llm_api_key: str = ''
    llm_base_url: str = 'https://api.openai.com/v1'
    whisper_model: str = 'small'
    whisper_device: str = 'cpu'
    whisper_compute_type: str = 'int8'


settings = Settings()
settings.storage_root = settings.storage_root.resolve()
settings.storage_root.mkdir(parents=True, exist_ok=True)
