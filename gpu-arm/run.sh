#!/usr/bin/env bash
# Arm CPU + NVIDIA GPU (e.g. GH200, Ubuntu aarch64 with CUDA): build llama.cpp with CUDA,
# load each model fully on the GPU, run the Japanese task set, write results/.
set -euo pipefail
cd "$(dirname "$0")"
LLAMA_TAG=${LLAMA_TAG:-b12939}
mkdir -p results models logs

{
  echo "## machine"; uname -a; nvidia-smi; (nvcc --version || echo "nvcc not found") ; df -h .
} > results/machine.txt 2>&1
cat results/machine.txt

# models: label | url | sampling
cat > models.tsv <<'EOF'
inkling-2-mini_IQ4_NL	https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF/resolve/main/Inkling-2-Mini-IQ4_NL.gguf	{"temperature":1.0,"top_p":1.0,"top_k":0,"min_p":0.0}
inkling-2-mini_Q8_0	https://huggingface.co/ggml-org/Inkling-2-Mini-GGUF/resolve/main/Inkling-2-Mini-Q8_0.gguf	{"temperature":1.0,"top_p":1.0,"top_k":0,"min_p":0.0}
gemma-4-31b_Q4_K_M	https://huggingface.co/unsloth/gemma-4-31B-it-GGUF/resolve/main/gemma-4-31B-it-Q4_K_M.gguf	{"temperature":1.0,"top_p":0.95,"top_k":64}
gemma-4-31b_Q8_0	https://huggingface.co/unsloth/gemma-4-31B-it-GGUF/resolve/main/gemma-4-31B-it-Q8_0.gguf	{"temperature":1.0,"top_p":0.95,"top_k":64}
qwen3.8-27b_UD-Q4_K_M	https://huggingface.co/unsloth/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-UD-Q4_K_M.gguf	{"temperature":0.6,"top_p":0.95,"top_k":20}
qwen3.8-27b_Q8_0	https://huggingface.co/unsloth/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-Q8_0.gguf	{"temperature":0.6,"top_p":0.95,"top_k":20}
EOF

# download all models in the background while llama.cpp builds
while IFS=$'\t' read -r label url sampling; do
  [ -f "models/$label.gguf" ] || (curl -sSL --fail -o "models/$label.gguf.part" "$url" && mv "models/$label.gguf.part" "models/$label.gguf") < /dev/null &
done < models.tsv

if [ ! -x llama.cpp/build/bin/llama-server ]; then
  rm -rf llama.cpp
  git clone -q --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp
  cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=ON -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF > logs/cmake.log 2>&1
  cmake --build llama.cpp/build -j "$(nproc)" --target llama-server > logs/build.log 2>&1
fi
llama.cpp/build/bin/llama-server --version 2>&1 | tee results/llama-version.txt

echo "waiting for downloads..."; wait; ls -lh models

python3 -I tasks.py
while IFS=$'\t' read -r label url sampling; do
  echo "=== $label"
  llama.cpp/build/bin/llama-server -m "models/$label.gguf" -ngl 999 -c 49152 --jinja --port 8080 > "logs/$label.server.log" 2>&1 < /dev/null &
  pid=$!
  for i in $(seq 1 120); do
    sleep 5
    if curl -sf http://127.0.0.1:8080/health > /dev/null; then break; fi
    if ! kill -0 "$pid" 2> /dev/null; then echo "server exited"; break; fi
  done
  grep -E "arch|offloaded|CUDA0 model buffer|error|unknown" "logs/$label.server.log" | head -20 | tee "results/$label.load.txt" || true
  python3 -I bench.py "$label" "$sampling" < /dev/null || echo "bench failed for $label"
  kill "$pid" 2> /dev/null || true; wait "$pid" 2> /dev/null || true
done < models.tsv

python3 -I summary.py | tee results/summary.md
tar czf results.tgz results logs
echo "done: $(pwd)/results.tgz"
