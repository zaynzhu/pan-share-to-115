from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    p115_cookie: str = Field(default="", alias="P115_COOKIE")
    pan123_cookie: str = Field(default="", alias="PAN123_COOKIE")
    quark_cookie: str = Field(default="", alias="QUARK_COOKIE")
    tianyi_cookie: str = Field(default="", alias="TIANYI_COOKIE")
    browser_id: str = Field(default="", alias="BROWSER_ID")
    user_agent: str = Field(
        default=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        alias="USER_AGENT",
    )
    download_timeout: int = Field(default=300, alias="DOWNLOAD_TIMEOUT")
    api_key: str = Field(default="", alias="API_KEY")
    upload_delay: float = Field(default=5.0, alias="UPLOAD_DELAY")
    max_file_size: int = Field(default=0, alias="MAX_FILE_SIZE")

    class Config:
        env_file = ".env"
        extra = "ignore"
