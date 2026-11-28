from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="USBIPGUI_")

    host: str = "0.0.0.0"
    port: int = Field(default=8080, ge=1, le=65535)
    usbip_port: int = Field(default=3240, ge=1, le=65535)
    # Prefix usbip commands with sudo -n (requires sudoers configuration)
    use_sudo: bool = True
    log_level: str = "info"


settings = Settings()
