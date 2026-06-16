# TeleChat-Lab

<div align="center">

🌌 **星辰大模型本地部署与多端集成实验**

*央企自研大模型工程化实践 — 从模型部署到多端调用全链路*

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com)

</div>

---

## 📖 项目简介

TeleChat-Lab 是一个展示**中国电信星辰大模型 (TeleChat) 本地化部署与多端集成**能力的工程化项目。

本项目完整覆盖：
- 🚀 **模型部署**：Ollama / vLLM 本地部署 TeleChat2-7B
- 🔌 **API 服务**：FastAPI 封装，兼容 OpenAI 接口格式
- 📱 **多端集成**：Web (React) / CLI / Android 三端调用示例
- 📊 **性能评测**：TTFT、TPS、端到端延迟基准测试
- 🐳 **容器化**：Docker Compose 一键启动

## 🏗️ 项目结构

```
telechat-lab/
├── deploy/                 # 部署方案
│   ├── ollama/             #   Ollama 部署 (Mac/Linux)
│   │   ├── Modelfile       #     模型配置
│   │   └── setup.sh        #     一键部署脚本
│   └── docker/             #   Docker 部署
│       ├── Dockerfile
│       └── docker-compose.yml
├── server/                 # API 服务 (FastAPI)
│   ├── main.py             #   入口
│   ├── routers/            #   路由
│   │   ├── chat.py         #     对话接口 (OpenAI 兼容)
│   │   └── health.py       #     健康检查
│   └── core/               #   核心模块
│       ├── config.py       #     配置管理
│       └── model_client.py #     模型调用封装
├── clients/                # 多端客户端
│   ├── web/                #   React H5 Demo
│   ├── cli/                #   命令行工具
│   └── android/            #   Android Compose Demo (规划中)
├── scripts/                # 工具脚本
│   └── run_benchmark.py    #   性能评测
└── docs/                   # 文档
    ├── architecture.md     #   架构设计
    ├── model-matrix.md     #   模型矩阵
    └── benchmark.md        #   性能报告
```

## ⚡ 快速开始

### 前置条件

- Python 3.10+
- [Ollama](https://ollama.com) (本地推理)
- 8GB+ 内存 (推荐 16GB+)

### 1. 部署模型

```bash
# 一键部署 (macOS / Linux)
cd deploy/ollama
chmod +x setup.sh
./setup.sh
```

或手动：

```bash
# 安装 Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 拉取模型 (以 Qwen2.5 为例，TeleChat2 需自行转换 GGUF)
ollama pull qwen2.5:7b

# 创建 TeleChat2 模型 (需先转换 GGUF)
ollama create telechat2 -f Modelfile
```

### 2. 启动 API 服务

```bash
cd server
pip install -r requirements.txt
python main.py
```

服务启动后访问：
- API 文档: http://localhost:8080/docs
- 健康检查: http://localhost:8080/health

### 3. 测试调用

```bash
# 健康检查
curl http://localhost:8080/health

# 对话请求
curl -X POST http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "telechat2",
    "messages": [{"role": "user", "content": "你好，请介绍一下你自己"}]
  }'
```

### 4. 启动 Web Demo

```bash
cd clients/web
npm install
npm run dev
```

浏览器打开 http://localhost:3000

### 5. 命令行客户端

```bash
# 交互式对话
python clients/cli/telechat_cli.py

# 单轮问答
python clients/cli/telechat_cli.py --ask "什么是机器学习？"

# 流式输出
python clients/cli/telechat_cli.py --stream --ask "写一首关于AI的诗"
```

### 6. 性能评测

```bash
python scripts/run_benchmark.py
```

## 🐳 Docker 部署

```bash
cd deploy/docker
docker-compose up -d
```

## 🔧 配置

通过环境变量配置：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `TELECHAT_PROVIDER` | `ollama` | 模型后端 (ollama/vllm/openai) |
| `TELECHAT_MODEL` | `telechat2` | 模型名称 |
| `TELECHAT_BASE_URL` | `http://localhost:11434/v1` | API 端点 |
| `TELECHAT_HOST` | `0.0.0.0` | 服务监听地址 |
| `TELECHAT_PORT` | `8080` | 服务端口 |

## 📚 文档

- [架构设计](docs/architecture.md)
- [星辰大模型矩阵](docs/model-matrix.md)
- [性能评测报告](docs/benchmark.md)

## 🎯 技术栈

| 层级 | 技术 |
|------|------|
| 模型推理 | Ollama / vLLM |
| API 服务 | FastAPI + httpx |
| Web 前端 | React + TypeScript + Vite |
| CLI 工具 | Python + httpx |
| 容器化 | Docker + Docker Compose |
| 性能测试 | Python + 统计分析 |

## 📄 License

MIT License

---

<div align="center">
  <sub>Powered by 星辰大模型 · 中国电信人工智能研究院 (TeleAI)</sub>
</div>
