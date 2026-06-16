"""
对话接口

提供 OpenAI 兼容的 /v1/chat/completions 端点，
支持普通对话和流式输出。
"""

import logging
import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from server.core import get_config, ModelClient

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["chat"])


# ── 请求/响应模型 ──────────────────────────────────

class Message(BaseModel):
    role: str = Field(..., description="角色: system / user / assistant")
    content: str = Field(..., description="消息内容")


class ChatRequest(BaseModel):
    model: str = Field(default="telechat2", description="模型名称")
    messages: list[Message] = Field(..., description="对话历史")
    temperature: Optional[float] = Field(default=0.7, ge=0, le=2)
    max_tokens: Optional[int] = Field(default=2048, ge=1, le=32768)
    stream: bool = Field(default=False, description="是否流式输出")


class ChatChoice(BaseModel):
    index: int = 0
    message: Message
    finish_reason: str = "stop"


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatResponse(BaseModel):
    id: str = ""
    object: str = "chat.completion"
    created: int = 0
    model: str = ""
    choices: list[ChatChoice]
    usage: Usage = Usage()


# ── 路由 ────────────────────────────────────────────

@router.post("/chat/completions", response_model=ChatResponse)
async def chat_completions(request: ChatRequest):
    """对话补全接口（兼容 OpenAI API 格式）"""
    config = get_config()
    client = ModelClient(config.model)

    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    if request.stream:
        # 流式输出
        async def generate():
            try:
                async for token in client.chat_stream(
                    messages=messages,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                ):
                    chunk = {
                        "id": f"chatcmpl-{int(time.time())}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": request.model,
                        "choices": [{
                            "index": 0,
                            "delta": {"content": token},
                            "finish_reason": None,
                        }],
                    }
                    yield f"data: {__import__('json').dumps(chunk)}\n\n"
                yield "data: [DONE]\n\n"
            except Exception as e:
                logger.error(f"Stream error: {e}")
                yield f"data: {__import__('json').dumps({'error': str(e)})}\n\n"
            finally:
                await client.close()

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # 非流式输出
    try:
        reply = await client.chat(
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()

    return ChatResponse(
        id=f"chatcmpl-{int(time.time())}",
        created=int(time.time()),
        model=request.model,
        choices=[
            ChatChoice(
                message=Message(role="assistant", content=reply),
            )
        ],
    )


@router.get("/models")
async def list_models():
    """列出可用模型"""
    config = get_config()
    return {
        "object": "list",
        "data": [
            {
                "id": config.model.model_name,
                "object": "model",
                "owned_by": config.model.provider,
            }
        ],
    }
