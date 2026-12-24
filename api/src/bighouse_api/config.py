import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[3]


# -- pydantic se encarga de si no encuentra las variables de entorno en el key_vault por ser local de buscarlos por nombre en el .env e ignorar los que sobren
class Settings(BaseSettings):

    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    # --Base de datos--
    database_url: str

    # --Supabase auth--
    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str

    # --R2 storage--
    r2_bucket_endpoint: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str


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
        supabase_secret_key = kv.get_secret("SUPABASE-SECRET-KEY").value,

        r2_bucket_endpoint = kv.get_secret("R2-BUCKET-ENDPOINT").value,
        r2_access_key_id = kv.get_secret("R2-ACCESS-KEY-ID").value,
        r2_secret_access_key = kv.get_secret("R2-SECRET-ACCESS-KEY").value,
        r2_bucket_name = kv.get_secret("R2-BUCKET-NAME").value
    )

settings = load_settings()





