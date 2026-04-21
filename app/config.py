from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "SIRET Check"
    app_env: str = "dev"
    app_debug: bool = False
    app_secret_key: str = Field(min_length=16)

    database_url: str = "postgresql+psycopg://siret:siret@localhost:5432/siret"
    redis_url: str = "redis://localhost:6379/0"

    insee_api_base_url: str = "https://api.insee.fr/api-sirene/3.11"
    insee_api_key: str = ""
    insee_cache_ttl: int = 86_400

    salesforce_client_id: str = ""
    salesforce_client_secret: str = ""
    salesforce_login_url: str = "https://login.salesforce.com"

    dynamics_tenant_id: str = ""
    dynamics_client_id: str = ""
    dynamics_client_secret: str = ""
    dynamics_resource_url: str = ""

    sync_batch_size: int = 200
    sync_rate_limit_per_min: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
