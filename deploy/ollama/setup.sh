#!/usr/bin/env bash
# ============================================================
# TeleChat-Lab 一键部署脚本 (Ollama + TeleChat2)
#
# 用法:
#   chmod +x setup.sh
#   ./setup.sh
#
# 前置条件:
#   - macOS / Linux
#   - 已安装 Ollama (curl -fsSL https://ollama.com/install.sh | sh)
#   - 至少 8GB 可用内存 (推荐 16GB+)
# ============================================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

# ── 检查依赖 ──────────────────────────────────────

check_deps() {
    log_info "检查依赖..."

    if ! command -v ollama &>/dev/null; then
        log_error "未找到 Ollama，请先安装: curl -fsSL https://ollama.com/install.sh | sh"
        exit 1
    fi
    log_info "  ✓ Ollama $(ollama --version 2>/dev/null || echo 'installed')"

    if ! command -v python3 &>/dev/null; then
        log_error "未找到 Python3"
        exit 1
    fi
    log_info "  ✓ Python $(python3 --version)"

    if ! command -v git &>/dev/null; then
        log_error "未找到 Git"
        exit 1
    fi
    log_info "  ✓ Git $(git --version | awk '{print $3}')"
}

# ── 下载并转换模型 ────────────────────────────────

setup_model() {
    local MODEL_DIR="${1:-./models/TeleChat2-7B}"
    local MODEL_NAME="${2:-telechat2}"

    log_info "准备 TeleChat2-7B 模型..."

    # 检查是否已有 GGUF 文件
    if ls "${MODEL_DIR}"/*.gguf &>/dev/null 2>&1; then
        log_info "  发现已有 GGUF 文件，跳过转换"
        GGUF_FILE=$(ls "${MODEL_DIR}"/*.gguf | head -1)
    else
        # 下载模型 (从 ModelScope，国内更快)
        if [ ! -d "${MODEL_DIR}" ]; then
            log_info "  从 ModelScope 下载模型权重..."
            pip3 install modelscope -q
            python3 -c "
from modelscope import snapshot_download
snapshot_download('TeleAI/TeleChat2-7B', cache_dir='${MODEL_DIR}')
"
        fi

        # 转换为 GGUF
        log_info "  转换为 GGUF 格式..."
        if [ ! -f "llama.cpp/convert_hf_to_gguf.py" ]; then
            git clone --depth 1 https://github.com/ggerganov/llama.cpp.git
        fi
        python3 llama.cpp/convert_hf_to_gguf.py \
            "${MODEL_DIR}" \
            --outtype f16 \
            --outfile "${MODEL_DIR}/telechat2-7b-f16.gguf"

        GGUF_FILE="${MODEL_DIR}/telechat2-7b-f16.gguf"
    fi

    log_info "  GGUF 文件: ${GGUF_FILE}"

    # 创建 Ollama 模型
    log_info "  创建 Ollama 模型: ${MODEL_NAME}"

    cat > /tmp/telechat2.Modelfile << EOF
FROM ${GGUF_FILE}

PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER top_k 40
PARAMETER num_ctx 4096

TEMPLATE """{{ if .System }}<|system|>
{{ .System }}<|end|>
{{ end }}{{ if .Prompt }}<|user|>
{{ .Prompt }}<|end|>
{{ end }}<|assistant|>
"""
EOF

    ollama create "${MODEL_NAME}" -f /tmp/telechat2.Modelfile 2>/dev/null || true
    log_info "  ✓ 模型创建完成"
}

# ── 安装 Python 依赖 ──────────────────────────────

setup_server() {
    log_info "安装 API 服务依赖..."
    cd "$(dirname "$0")/../server"
    pip3 install -r requirements.txt -q
    log_info "  ✓ 依赖安装完成"
}

# ── 验证部署 ──────────────────────────────────────

verify() {
    local MODEL_NAME="${1:-telechat2}"

    log_info "验证部署..."

    # 检查 Ollama 模型
    if ollama list | grep -q "${MODEL_NAME}"; then
        log_info "  ✓ 模型 ${MODEL_NAME} 已就绪"
    else
        log_warn "  ✗ 模型 ${MODEL_NAME} 未找到"
        return 1
    fi

    # 测试推理
    log_info "  测试推理..."
    RESPONSE=$(ollama run "${MODEL_NAME}" "你好，请用一句话介绍你自己。" 2>/dev/null)
    if [ -n "$RESPONSE" ]; then
        log_info "  ✓ 推理测试通过"
        echo "     回复: ${RESPONSE:0:80}..."
    else
        log_warn "  ✗ 推理测试失败"
        return 1
    fi
}

# ── 主流程 ────────────────────────────────────────

main() {
    echo ""
    echo "  ╔══════════════════════════════════════╗"
    echo "  ║   TeleChat-Lab 一键部署脚本         ║"
    echo "  ║   星辰大模型本地部署 (Ollama)       ║"
    echo "  ╚══════════════════════════════════════╝"
    echo ""

    check_deps
    setup_model "$@"
    setup_server
    verify "$@"

    echo ""
    log_info "部署完成！"
    echo ""
    echo "  启动 API 服务:"
    echo "    cd server && python main.py"
    echo ""
    echo "  测试调用:"
    echo "    curl http://localhost:8080/health"
    echo "    curl -X POST http://localhost:8080/v1/chat/completions \\"
    echo "      -H 'Content-Type: application/json' \\"
    echo '      -d '"'"'{"model":"telechat2","messages":[{"role":"user","content":"你好"}]}'"'"'"
    echo ""
}

main "$@"
