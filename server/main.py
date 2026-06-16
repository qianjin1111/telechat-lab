"""
TeleChat-Lab API Server

星辰大模型本地部署 API 服务，兼容 OpenAI 接口格式。
支持 Ollama / vLLM / 云端 API 三种后端。

启动方式 (从项目根目录):
    uvicorn server.main:app --host 0.0.0.0 --port 8080 --reload
    python -m server.main
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.core import get_config
from server.routers import chat_router, health_router

# 日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# 配置
config = get_config()

# 应用
app = FastAPI(
    title="TeleChat-Lab API",
    description="星辰大模型本地部署 API 服务 — 兼容 OpenAI 接口格式",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.server.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由
app.include_router(health_router)
app.include_router(chat_router)


@app.on_event("startup")
async def startup():
    logger.info(f"Provider: {config.model.provider}")
    logger.info(f"Model: {config.model.model_name}")
    logger.info(f"Base URL: {config.model.base_url}")
    logger.info(f"Server: {config.server.host}:{config.server.port}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server.main:app",
        host=config.server.host,
        port=config.server.port,
        reload=config.server.debug,
        log_level="info",
    )
