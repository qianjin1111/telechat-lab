#!/usr/bin/env python3
"""
TeleChat-Lab 本地推理性能评测

测试维度:
  - 首 token 延迟 (TTFT)
  - 生成速度 (tokens/s)
  - 端到端延迟
  - 内存占用

用法:
  python run_benchmark.py
  python run_benchmark.py --url http://192.168.1.100:8080 --rounds 10
"""

import argparse
import json
import os
import statistics
import time
from dataclasses import dataclass, field
from typing import Optional

import httpx

# ── 测试用例 ────────────────────────────────────────

BENCHMARK_PROMPTS = [
    # 短文本
    ("短文本", "请用一句话介绍人工智能。"),
    # 中等长度
    ("中等文本", "请详细解释什么是机器学习中的过拟合现象，以及常用的防止过拟合的方法有哪些？"),
    # 代码生成
    ("代码生成", "请用 Python 写一个二分查找算法，包含注释和测试用例。"),
    # 长文本
    ("长文本", "请写一篇关于中国人工智能产业发展的短文，不少于500字。"),
    # 逻辑推理
    ("逻辑推理", "甲说：乙在说谎。乙说：丙在说谎。丙说：甲和乙都在说谎。请问谁在说真话？请逐步推理。"),
]


@dataclass
class BenchmarkResult:
    category: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    ttft_ms: float = 0       # Time To First Token
    total_time_ms: float = 0
    tokens_per_second: float = 0
    error: Optional[str] = None


@dataclass
class BenchmarkReport:
    results: list[BenchmarkResult] = field(default_factory=list)
    model: str = ""
    base_url: str = ""

    @property
    def avg_ttft(self) -> float:
        valid = [r.ttft_ms for r in self.results if not r.error]
        return statistics.mean(valid) if valid else 0

    @property
    def avg_tps(self) -> float:
        valid = [r.tokens_per_second for r in self.results if not r.error]
        return statistics.mean(valid) if valid else 0

    @property
    def avg_latency(self) -> float:
        valid = [r.total_time_ms for r in self.results if not r.error]
        return statistics.mean(valid) if valid else 0

    @property
    def success_rate(self) -> float:
        if not self.results:
            return 0
        success = sum(1 for r in self.results if not r.error)
        return success / len(self.results) * 100


def run_benchmark(base_url: str, model: str, rounds: int = 3) -> BenchmarkReport:
    """运行性能评测"""
    report = BenchmarkReport(model=model, base_url=base_url)

    print(f"\n{'='*60}")
    print(f"  TeleChat-Lab 性能评测")
    print(f"  模型: {model}")
    print(f"  端点: {base_url}")
    print(f"  轮次: {rounds}")
    print(f"{'='*60}\n")

    with httpx.Client(timeout=180.0) as client:
        for category, prompt in BENCHMARK_PROMPTS:
            for r in range(rounds):
                label = f"[{category}] 第{r+1}轮"
                print(f"  {label}...", end=" ", flush=True)

                try:
                    start = time.perf_counter()
                    first_token_time = None
                    total_tokens = 0

                    with client.stream(
                        "POST",
                        f"{base_url}/v1/chat/completions",
                        headers={"Content-Type": "application/json"},
                        json={
                            "model": model,
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": 0.7,
                            "max_tokens": 1024,
                            "stream": True,
                        },
                    ) as response:
                        response.raise_for_status()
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
                                        if first_token_time is None:
                                            first_token_time = time.perf_counter()
                                        total_tokens += 1
                                except (json.JSONDecodeError, KeyError):
                                    continue

                    end = time.perf_counter()
                    ttft = (first_token_time - start) * 1000 if first_token_time else 0
                    total_ms = (end - start) * 1000
                    tps = total_tokens / (end - first_token_time) if first_token_time and total_tokens else 0

                    result = BenchmarkResult(
                        category=category,
                        completion_tokens=total_tokens,
                        ttft_ms=round(ttft, 1),
                        total_time_ms=round(total_ms, 1),
                        tokens_per_second=round(tps, 1),
                    )
                    report.results.append(result)
                    print(f"✓ TTFT={ttft:.0f}ms  TPS={tps:.1f}  tokens={total_tokens}")

                except Exception as e:
                    result = BenchmarkResult(category=category, error=str(e))
                    report.results.append(result)
                    print(f"✗ {e}")

    return report


def print_report(report: BenchmarkReport):
    """打印评测报告"""
    print(f"\n{'='*60}")
    print(f"  评测报告")
    print(f"{'='*60}")

    # 汇总
    print(f"\n  📊 汇总指标")
    print(f"  {'─'*40}")
    print(f"  平均首Token延迟:  {report.avg_ttft:.0f} ms")
    print(f"  平均生成速度:     {report.avg_tps:.1f} tokens/s")
    print(f"  平均端到端延迟:   {report.avg_latency:.0f} ms")
    print(f"  成功率:           {report.success_rate:.0f}%")

    # 分类汇总
    print(f"\n  📋 分类评测")
    print(f"  {'─'*40}")
    categories = {}
    for r in report.results:
        if r.category not in categories:
            categories[r.category] = []
        categories[r.category].append(r)

    print(f"  {'类别':<12} {'TTFT(ms)':>8} {'TPS':>8} {'延迟(ms)':>8}")
    print(f"  {'─'*40}")
    for cat, results in categories.items():
        valid = [r for r in results if not r.error]
        if valid:
            avg_ttft = statistics.mean([r.ttft_ms for r in valid])
            avg_tps = statistics.mean([r.tokens_per_second for r in valid])
            avg_lat = statistics.mean([r.total_time_ms for r in valid])
            print(f"  {cat:<12} {avg_ttft:>8.0f} {avg_tps:>8.1f} {avg_lat:>8.0f}")

    print(f"\n{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="TeleChat-Lab 性能评测")
    parser.add_argument(
        "--url", default=os.getenv("TELECHAT_BASE_URL", "http://localhost:8080"),
        help="API 服务地址"
    )
    parser.add_argument(
        "--model", default=os.getenv("TELECHAT_MODEL", "telechat2"),
        help="模型名称"
    )
    parser.add_argument(
        "--rounds", type=int, default=2,
        help="每个测试用例的重复轮次"
    )
    args = parser.parse_args()

    report = run_benchmark(args.url, args.model, args.rounds)
    print_report(report)


if __name__ == "__main__":
    main()
