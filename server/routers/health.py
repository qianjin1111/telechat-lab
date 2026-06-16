"""健康检查接口"""

from fastapi import APIRouter

from server.core import get_config

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """服务健康检查"""
    config = get_config()
    return {
        "status": "ok",
        "provider": config.model.provider,
        "model": config.model.model_name,
        "base_url": config.model.base_url,
    }


@router.get("/")
async def root():
    """根路径"""
    return {
        "service": "TeleChat-Lab API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }
