
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "FT-02 Financial Scam Prevention Assistant"

    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "sqlite:///./ft02.db"

    # Comma-separated email allowlist for dataset reviewers.
    # Empty means reviewer access is disabled.
    REVIEWER_EMAILS: str = ""

    SECRET_KEY: str = Field(min_length=32)

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        gt=0,
        le=1440
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if len(value.strip()) < 32:
            raise ValueError(
                "SECRET_KEY must contain at least 32 characters."
            )

        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
