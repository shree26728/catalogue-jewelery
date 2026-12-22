from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    DATABASE_URL: str
    GOOGLE_CLOUD_PROJECT: str | None = None
    FIREBASE_USE_DEFAULT_CREDENTIALS: bool = False

    APP_NAME: str = "Ecommerce Backend"

    DEBUG: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()