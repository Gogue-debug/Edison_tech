from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = Field(..., env="DATABASE_URL")
    anthropic_api_key: str = Field(..., env="ANTHROPIC_API_KEY")

    jwt_secret_key: str = Field(..., env="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=480, env="JWT_EXPIRE_MINUTES")

    email_polling_enabled: bool = Field(default=False, env="EMAIL_POLLING_ENABLED")
    email_imap_host: str = Field(default="imap.gmail.com", env="EMAIL_IMAP_HOST")
    email_imap_port: int = Field(default=993, env="EMAIL_IMAP_PORT")
    email_address: str = Field(default="", env="EMAIL_ADDRESS")
    email_password: str = Field(default="", env="EMAIL_PASSWORD")
    email_poll_interval_seconds: int = Field(default=120, env="EMAIL_POLL_INTERVAL_SECONDS")

    pdf_output_dir: str = Field(default=".tmp/pdfs", env="PDF_OUTPUT_DIR")

    cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:3000",
        env="CORS_ORIGINS",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
