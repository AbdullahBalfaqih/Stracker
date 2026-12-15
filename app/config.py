from functools import lru_cache
from typing import Literal
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    environment: Literal["development", "production", "test"] = "development"
    database_url: str = "sqlite:///./paritylens.db"
    public_origin: str = "http://localhost:3000"
    jwt_secret: SecretStr = SecretStr("local-development-only-change-before-deploy-0123456789")
    jwt_ttl_seconds: int = Field(1800, ge=60, le=86400)
    coingecko_api_key: SecretStr = SecretStr("")
    coingecko_plan: Literal["pro", "demo"] = "pro"
    finnhub_api_key: SecretStr = SecretStr("")
    solana_rpc_url: SecretStr = SecretStr("https://api.mainnet-beta.solana.com")
    poll_seconds: int = Field(60, ge=30, le=3600)
    max_quote_age_seconds: int = Field(180, ge=30, le=900)
    max_clock_skew_seconds: int = Field(90, ge=1, le=300)
    minimum_liquidity_usd: str = "25000"
    reference_is_realtime: bool = False
    max_assets: int = Field(10, ge=1, le=100)
    provider_rpm: int = Field(45, ge=1, le=500)
    allow_fixture_demo: bool = False
    collector_secret: SecretStr = SecretStr("")
    auto_migrate_dev: bool = True
    cors_origins: list[str] = []

    @model_validator(mode="after")
    def production_safety(self):
        if self.environment == "production":
            if len(self.jwt_secret.get_secret_value()) < 48 or self.jwt_secret.get_secret_value().startswith(
                "local-"
            ):
                raise ValueError("Production requires a unique JWT_SECRET of at least 48 characters")
            if self.collector_secret.get_secret_value() and len(self.collector_secret.get_secret_value()) < 32:
                raise ValueError("COLLECTOR_SECRET must be at least 32 characters when configured")
            if not self.public_origin.startswith("https://"):
                raise ValueError("Production requires an HTTPS PUBLIC_ORIGIN")
            if self.auto_migrate_dev or self.allow_fixture_demo:
                raise ValueError("Production requires AUTO_MIGRATE_DEV=false and ALLOW_FIXTURE_DEMO=false")
        return self


@lru_cache
def get_settings():
    return Settings()
