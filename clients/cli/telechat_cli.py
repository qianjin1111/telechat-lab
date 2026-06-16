#!/usr/bin/env python3
"""
TeleChat-Lab CLI 客户端

命令行交互式对话工具，支持:
  - 单轮问答
  - 多轮对话
  - 流式输出
  - 自定义 API 端点

用法:
  python telechat_cli.py                          # 交互式对话
  python telechat_cli.py --ask "你好"              # 单轮问答
  python telechat_cli.py --stream --ask "写一首诗"  # 流式输出
  python telechat_cli.py --url http://192.168.1.100:8080  # 指定服务地址
"""

import argparse
import json
import os
import sys
from typing import Optional

import httpx

# ── 配置 ────────────────────────────────────────────

DEFAULT_BASE_URL = os.getenv("TELECHAT_BASE_URL", "http://localhost:8080")
DEFAULT_MODEL = os.getenv("TELECHAT_MODEL", "telechat2")

# ANSI 颜色
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RESET = "\033[0m"
BOLD = "\033[1m"


# ── 客户端 ──────────────────────────────────────────

class TeleChatCLI:
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.messages: list[dict] = []

    def _headers(self) -> dict:
        return {"Content-Type": "application/json"}

    def chat(self, prompt: str) -> str:
        """发送对话请求"""
        self.messages.append({"role": "user", "content": prompt})

        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json={
                    "model": self.model,
                    "messages": self.messages,
                    "temperature": 0.7,
                    "max_tokens": 2048,
                },
            )
            response.raise_for_status()
            data = response.json()
            reply = data["choices"][0]["message"]["content"]
            self.messages.append({"role": "assistant", "content": reply})
            return reply

    def chat_stream(self, prompt: str):
        """流式对话"""
        self.messages.append({"role": "user", "content": prompt})

        with httpx.Client(timeout=120.0) as client:
            with client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json={
                    "model": self.model,
                    "messages": self.messages,
                    "temperature": 0.7,
                    "max_tokens": 2048,
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                full_reply = ""
                for line in response.iter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                print(content, end="", flush=True)
                                full_reply += content
                        except (json.JSONDecodeError, KeyError):
                            continue
                print()  # 换行
                self.messages.append({"role": "assistant", "content": full_reply})

    def health_check(self) -> bool:
        """检查服务是否可用"""
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(f"{self.base_url}/health")
                if resp.status_code == 200:
                    data = resp.json()
                    print(f"{GREEN}✓{RESET} 服务状态: {data.get('status', 'unknown')}")
                    print(f"  模型: {data.get('model', 'N/A')}")
                    print(f"  后端: {data.get('provider', 'N/A')}")
                    return True
        except Exception as e:
            print(f"{YELLOW}✗{RESET} 服务不可用: {e}")
            return False
        return False


# ── 交互式对话 ──────────────────────────────────────

def interactive_mode(cli: TeleChatCLI, stream: bool):
    """交互式多轮对话"""
    print(f"\n{BOLD}TeleChat-Lab CLI{RESET}")
    print(f"模型: {CYAN}{cli.model}{RESET}  |  端点: {cli.base_url}")
    print(f"输入 {YELLOW}/clear{RESET} 清空上下文, {YELLOW}/exit{RESET} 退出\n")

    while True:
        try:
            prompt = input(f"{GREEN}你>{RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n再见！")
            break

        if not prompt:
            continue
        if prompt == "/exit":
            print("再见！")
            break
        if prompt == "/clear":
            cli.messages = []
            print("上下文已清空\n")
            continue

        print(f"{CYAN}AI>{RESET} ", end="", flush=True)

        try:
            if stream:
                cli.chat_stream(prompt)
            else:
                reply = cli.chat(prompt)
                print(reply)
        except Exception as e:
            print(f"\n{YELLOW}错误: {e}{RESET}")
        print()


# ── 入口 ────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="TeleChat-Lab CLI — 星辰大模型命令行客户端"
    )
    parser.add_argument(
        "--url", default=DEFAULT_BASE_URL,
        help=f"API 服务地址 (默认: {DEFAULT_BASE_URL})"
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help=f"模型名称 (默认: {DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--ask", type=str,
        help="单轮问答 (非交互模式)"
    )
    parser.add_argument(
        "--stream", action="store_true",
        help="启用流式输出"
    )
    parser.add_argument(
        "--health", action="store_true",
        help="仅检查服务健康状态"
    )

    args = parser.parse_args()
    cli = TeleChatCLI(base_url=args.url, model=args.model)

    # 健康检查
    if args.health:
        sys.exit(0 if cli.health_check() else 1)

    # 检查服务
    if not cli.health_check():
        print(f"\n请先启动 API 服务: cd server && python main.py")
        sys.exit(1)

    # 单轮问答
    if args.ask:
        if args.stream:
            cli.chat_stream(args.ask)
        else:
            print(cli.chat(args.ask))
        return

    # 交互模式
    interactive_mode(cli, args.stream)


if __name__ == "__main__":
    main()
