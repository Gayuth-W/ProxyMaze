"""Application configuration, loaded from environment / .env."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Core API ---------------------------------------------------------
    database_url: str = "sqlite:///./watchtower.db"
    api_key: str = "wt_dev_local_key"
    cors_origins: str = "http://localhost:3000"
    seed_on_startup: bool = True

    # --- Scraper engine ---------------------------------------------------
    scraper_enabled: bool = False
    scraper_max_pages: int = 3
    scraper_min_delay_ms: int = 1500
    scraper_timeout_s: float = 30.0
    scraper_max_retries: int = 3
    scraper_interval_min: int = 30
    scraper_probe_ip: bool = False

    # --- Torch Labs residential proxy (paste literals from the dashboard) --
    torch_proxy_host: str = ""
    torch_proxy_port: int = 0
    torch_proxy_username: str = ""
    torch_proxy_password: str = ""
    torch_sticky_password_template: str = ""   # full STICKY password with {sid}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def proxy_configured(self) -> bool:
        return bool(
            self.torch_proxy_host
            and self.torch_proxy_port
            and self.torch_proxy_username
            and self.torch_proxy_password
        )


settings = Settings()
