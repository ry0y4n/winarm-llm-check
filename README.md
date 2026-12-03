# winarm-llm-check

Checks whether open-weight LLMs load and run on **Windows 11 on Arm** (GitHub-hosted `windows-11-arm` runner, CPU only):

- llama.cpp official Arm64 build (`win-cpu-arm64`): Inkling 2 Mini, Gemma 4 31B, Qwen3.8-27B
- Ollama Arm64 build (`ollama-windows-arm64.zip`): Inkling 2 Mini

The prompt (`prompt.txt`) is a short fictional memo in Japanese: summarize it, list the decisions, and answer a question that the memo does not cover.

GPU (CUDA on Windows on Arm) is out of scope: the runner has no GPU.

Results are in each workflow run's summary and artifacts.
