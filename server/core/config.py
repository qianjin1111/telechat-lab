"""
TeleChat-Lab 配置管理

支持通过环境变量或 .env 文件配置。
"""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ModelConfig:
    """模型配置"""
    provider: str = "ollama"           # ollama | vllm | openai
    model_name: str = "telechat2"      # 模型标识
    base_url: str = "http://localhost:11434/v1"  # API 端点
    api_key: str = "not-needed"        # Ollama 本地无需 key
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 0.9


@dataclass
class ServerConfig:
    """服务配置"""
    host: str = "0.0.0.0"
    port: int = 8080
    debug: bool = False
    cors_origins: list[str] = field(default_factory=lambda: ["*"])


@dataclass
class AppConfig:
    """应用总配置"""
    model: ModelConfig = field(default_factory=ModelConfig)
    server: ServerConfig = field(default_factory=ServerConfig)


def load_config() -> AppConfig:
    """从环境变量加载配置"""
    config = AppConfig()

    # 模型配置
    config.model.provider = os.getenv("TELECHAT_PROVIDER", "ollama")
    config.model.model_name = os.getenv("TELECHAT_MODEL", "telechat2")
    config.model.base_url = os.getenv(
        "TELECHAT_BASE_URL",
        "http://localhost:11434/v1"
    )
    config.model.api_key = os.getenv("TELECHAT_API_KEY", "not-needed")
    config.model.temperature = float(os.getenv("TELECHAT_TEMPERATURE", "0.7"))
    config.model.max_tokens = int(os.getenv("TELECHAT_MAX_TOKENS", "2048"))
    config.model.top_p = float(os.getenv("TELECHAT_TOP_P", "0.9"))

    # 服务配置
    config.server.host = os.getenv("TELECHAT_HOST", "0.0.0.0")
    config.server.port = int(os.getenv("TELECHAT_PORT", "8080"))
    config.server.debug = os.getenv("TELECHAT_DEBUG", "false").lower() == "true"

    return config


# 全局单例
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config
