import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):

    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    # --Base de datos--
    database_url: str

    # --Supabase auth--
    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str

def load_settings() -> Settings:

    vault_url = os.getenv("KEY_VAULT_URL")

    if not vault_url:
        return Settings()

    from azure.identity import DefaultAzureCredential
    from azure.keyvault.secrets import SecretClient

    kv = SecretClient(vault_url=vault_url,credential=DefaultAzureCredential())

    return Settings(
        database_url = kv.get_secret("DATABASE-URL").value,
        supabase_url = kv.get_secret("SUPABASE-URL").value,
        supabase_publishable_key = kv.get_secret("SUPABASE-PUBLISHABLE-KEY").value,
        supabase_secret_key = kv.get_secret("SUPABASE-SECRET-KEY").value 
    )

settings = load_settings()





