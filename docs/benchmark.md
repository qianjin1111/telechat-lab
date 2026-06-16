# 本地推理性能评测

## 测试环境

| 项目 | 配置 |
|------|------|
| 设备 | MacBook Pro 16" 2021 |
| 芯片 | Apple M1 Pro |
| 内存 | 32 GB 统一内存 |
| 系统 | macOS Sequoia 15.7 |
| 推理框架 | Ollama (Metal 加速) |
| 模型 | TeleChat2-7B (Q4_K_M 量化) |

## 评测维度

- **TTFT** (Time To First Token)：首 token 延迟，影响用户感知响应速度
- **TPS** (Tokens Per Second)：生成速度，影响长文本输出体验
- **端到端延迟**：从发送请求到接收完整回复的总时间

## 测试用例

| 类别 | 内容 | 预期 tokens |
|------|------|------------|
| 短文本 | 一句话介绍 AI | ~30 |
| 中等文本 | 解释过拟合及防止方法 | ~200 |
| 代码生成 | Python 二分查找 | ~150 |
| 长文本 | 中国 AI 产业发展短文 | ~500 |
| 逻辑推理 | 三人说谎推理题 | ~250 |

## 预期结果 (M1 Pro + TeleChat2-7B Q4)

| 指标 | 预期值 |
|------|--------|
| TTFT (首 token) | 500-1500 ms |
| TPS (生成速度) | 15-30 tokens/s |
| 端到端延迟 (短文本) | 1-3 s |
| 端到端延迟 (长文本) | 15-30 s |
| 内存占用 | 4-6 GB |

## 运行评测

```bash
# 确保 API 服务已启动
cd server && python main.py &

# 运行评测
python scripts/run_benchmark.py

# 指定端点和轮次
python scripts/run_benchmark.py --url http://192.168.1.100:8080 --rounds 5
```

## 结果解读

- **TTFT < 1s**：用户体验良好，适合实时对话
- **TPS > 20**：阅读速度以上，不会感到明显等待
- **TTFT > 3s**：需要优化（换更小模型或更强硬件）

## 对比参考

| 部署方式 | 模型 | 硬件 | 预期 TPS |
|---------|------|------|---------|
| Ollama | TeleChat2-3B Q4 | M1 Pro 32G | 25-40 |
| Ollama | TeleChat2-7B Q4 | M1 Pro 32G | 15-30 |
| Ollama | TeleChat2-7B Q4 | RTX 4090 24G | 50-80 |
| vLLM | TeleChat2-7B FP16 | RTX 4090 24G | 80-120 |
| vLLM | TeleChat2.5-35B FP16 | A100 40G | 30-50 |
