from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://aiautomation:changeme@localhost:5433/aiautomation"
    redis_url: str = "redis://localhost:6380/0"

    # Security
    secret_key: str = "your-super-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # LLM Providers
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    local_llm_url: Optional[str] = None
    local_llm_model: Optional[str] = None
    default_llm_provider: str = "openai"

    # Email
    email_imap_server: str = "imap.gmail.com"
    email_smtp_server: str = "smtp.gmail.com"
    email_imap_port: int = 993
    email_smtp_port: int = 587
    email_username: Optional[str] = None
    email_password: Optional[str] = None

    # Stripe
    stripe_secret_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    stripe_basic_price_id: Optional[str] = None
    stripe_pro_price_id: Optional[str] = None
    stripe_automation_price_id: Optional[str] = None

    # Application
    app_url: str = "http://localhost:3000"
    api_url: str = "http://localhost:8000"
    environment: str = "development"

    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "extra": "ignore",
    }


settings = Settings()
