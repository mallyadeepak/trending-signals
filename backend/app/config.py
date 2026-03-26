from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://trending:trending@localhost:5432/trending_signals"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Reddit API
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "TrendingSignals/1.0"

    # App settings
    signal_expiry_hours: int = 6
    scoring_window_minutes: int = 60
    max_topics_per_source: int = 50


settings = Settings()
