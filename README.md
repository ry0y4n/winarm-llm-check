# winarm-llm-check

Checks whether open-weight LLMs load and run on **Windows 11 on Arm** (GitHub-hosted `windows-11-arm` runner, CPU only):

- llama.cpp official Arm64 build (`win-cpu-arm64`): Inkling 2 Mini, Gemma 4 31B, Qwen3.8-27B
- Ollama Arm64 build (`ollama-windows-arm64.zip`): Inkling 2 Mini

The prompt (`prompt.txt`) is a short fictional memo in Japanese: summarize it, list the decisions, and answer a question that the memo does not cover.

GPU (CUDA on Windows on Arm) is out of scope: the runner has no GPU.

Results are in each workflow run's summary and artifacts.

## gpu-arm/: Arm CPU + NVIDIA GPU (Linux, e.g. GH200)

`bash gpu-arm/run.sh` builds llama.cpp with CUDA, loads Inkling 2 Mini, Gemma 4 31B and Qwen3.8-27B (4-bit and 8-bit) fully on the GPU, and runs a small Japanese task set (fictional bakery chain: memo summary, numbers in a table, a long document, strict JSON, rewrite). Results go to `gpu-arm/results/` and `gpu-arm/results.tgz`.
