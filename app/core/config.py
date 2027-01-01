from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GEBM Platform API"
    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://gebm_user:gebm_password@localhost:5432/gebm_db"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
