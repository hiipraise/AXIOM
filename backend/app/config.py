import secrets

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    env: str = "development"
    mongo_url: str = "mongodb://localhost:27017/axiom"
    db_name: str = "axiom"

    # Generates a secure random secret if none is provided.
    # In production, JWT_SECRET must always be set explicitly via env —
    # the generated fallback is ephemeral (lost on restart, breaking all sessions).
    jwt_secret: str = Field(default_factory=lambda: secrets.token_hex(32))

    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # 24 hours
    groq_api_key: str = ""
    groq_model: str

    # AI spend guard. Every generation is charged to the owner's Groq account,
    # so each user gets a daily allowance and the deployment pages itself once
    # total generations cross the alert threshold.
    ai_daily_quota: int = 100
    ai_daily_alert_calls: int = 500
    alert_webhook_url: str = ""
    frontend_url: str = "http://localhost:5173"
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    rapidapi_key: str = ""
    rapidapi_host: str = ""
    media_dir: str = "media"

    allowed_origins: str = "http://localhost:5173"

    admin_username: str = ""
    admin_email: str = ""
    admin_password: str = ""

    # Sendhiiv email API
    sendhiiv_api_key: str = ""
    sendhiiv_from_address: str = ""
    sendhiiv_from_name: str = "Proofwright"

    # OAuth — Google
    google_client_id: str = ""
    google_client_secret: str = ""

    # OAuth — LinkedIn
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""

    # Web Push (VAPID)
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_claim_email: str = "admin@axiomcv.site"

    # Error tracking (Sentry). Disabled unless a DSN is provided.
    sentry_dsn: str = ""
    sentry_release: str = ""
    sentry_traces_sample_rate: float = 0.0

    class Config:
        env_file = ".env"

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"

    @property
    def origins_list(self) -> list[str]:
        raw = self.allowed_origins.strip()
        if not raw:
            raise ValueError(
                "CORS allowed_origins is empty. "
                "Set ALLOWED_ORIGINS to comma-separated origins (e.g., 'https://axiomcv.site,https://www.axiomcv.site')."
            )
        origins = [o.strip() for o in raw.split(",") if o.strip()]
        if "*" in origins:
            raise ValueError(
                "CORS wildcard '*' is not allowed. "
                "Set ALLOWED_ORIGINS to explicit origins (e.g., 'https://axiomcv.site,https://www.axiomcv.site')."
            )
        if not origins:
            raise ValueError(
                "CORS allowed_origins is empty after parsing. "
                "Set ALLOWED_ORIGINS to comma-separated origins."
            )
        return origins

    @property
    def credentials_allowed(self) -> bool:
        return self.origins_list != ["*"]


settings = Settings()
