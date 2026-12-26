from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Fatykhov Tech API"
    app_env: str = "development"
    debug: bool = False
    database_url: str = "postgresql+psycopg://fatykhov:fatykhov@localhost:5432/fatykhov_tech"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
