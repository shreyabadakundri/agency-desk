from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "mysql+pymysql://agencydesk:agencydesk@localhost:3306/agencydesk?charset=utf8mb4"
    secret_key: str = "dev-secret-key-change-in-production"
    upload_dir: str = "uploads"
    access_token_expire_minutes: int = 60 * 24


settings = Settings()
