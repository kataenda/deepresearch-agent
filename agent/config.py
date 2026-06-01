import os
from dataclasses import dataclass


@dataclass
class Settings:
    croo_api_url: str = "https://api.croo.network"
    croo_ws_url: str = "wss://api.croo.network/ws"
    croo_sdk_key: str = ""
    anthropic_api_key: str = ""
    tavily_api_key: str = ""
    max_search_results: int = 8
    max_tokens: int = 2048
    model: str = "claude-sonnet-4-6"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            croo_api_url=os.environ.get("CROO_API_URL", "https://api.croo.network"),
            croo_ws_url=os.environ.get("CROO_WS_URL", "wss://api.croo.network/ws"),
            croo_sdk_key=os.environ["CROO_SDK_KEY"],
            anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
            tavily_api_key=os.environ["TAVILY_API_KEY"],
            max_search_results=int(os.environ.get("MAX_SEARCH_RESULTS", "8")),
            max_tokens=int(os.environ.get("MAX_TOKENS", "2048")),
            model=os.environ.get("MODEL", "claude-sonnet-4-6"),
        )
