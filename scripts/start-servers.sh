#!/usr/bin/env bash
# Start one llama-server (Windows build, called from WSL through interop).
# Usage: bash scripts/start-servers.sh sut|sut-e2b|judge|judge-think|judge-shared|embed|stop
# Run one chat model at a time: the 12B judge needs the whole GPU.

# Pinned models (2026-11-27, M05.3): --offline = load only the files already in the Hugging Face cache and
# never contact Hugging Face. Without it, -hf checks the repo at every start and can download a newer file,
# so the model under test or the judge could change with no change in this repo.
# Cached snapshot (Hugging Face commit) per model, in %USERPROFILE%\.cache\huggingface\hub\models--<repo>\snapshots\
#   google/gemma-4-E4B-it-qat-q4_0-gguf   4b4a2c1d584be7264f87aac328a1bc739ce81b6c
#   google/gemma-4-E2B-it-qat-q4_0-gguf   675cff42a74c774d6cb76f76d8eacb49b48c9b93
#   google/gemma-4-12B-it-qat-q4_0-gguf   29d097773436b69ff9feafd636ab4cf873786537
#   nomic-ai/nomic-embed-text-v1.5-GGUF   0188c9bf409793f810680a5a431e7b899c46104c
# llama.cpp build in use (llama-server.exe --version): 0.8.0-dev, build 11979, commit bf48103ad. A new build can
# change scores too (M05.3: same judge file on -ngl 24 vs -ngl 999 changed 3 of 4 relevancy probes).
# Update on purpose only: PIN= bash start-servers.sh judge  (empty PIN = online), then record the new commit
# here and rerun a labeled set before you trust new scores (a new file = a new judge version).
PIN="${PIN---offline}"   # default --offline; PIN= (set but empty) turns it off

case "$1" in
  sut)    # Gemma 4 E4B, model under test, port 8080
    llama-server.exe $PIN -hf google/gemma-4-E4B-it-qat-q4_0-gguf:Q4_0 -fa on --jinja \
      --temp 1.0 --top-p 0.95 --top-k 64 -ngl 999 --parallel 1 --cache-ram 0 \
      --no-mmproj -c 8192 --port 8080 --reasoning off
    ;;
  sut-e2b)  # Gemma 4 E2B, smaller comparison model (M03.4, M10), same settings as sut, port 8083
            # E4B + E2B + embed fit together in 8 GB VRAM; check with nvidia-smi before timing anything
    llama-server.exe $PIN -hf google/gemma-4-E2B-it-qat-q4_0-gguf:Q4_0 -fa on --jinja \
      --temp 1.0 --top-p 0.95 --top-k 64 -ngl 999 --parallel 1 --cache-ram 0 \
      --no-mmproj -c 8192 --port 8083 --reasoning off
    ;;
  judge)  # Gemma 4 12B, local judge, port 8081
    llama-server.exe $PIN -hf google/gemma-4-12B-it-qat-q4_0-gguf:Q4_0 -fa on --jinja \
      --temp 0 -ngl 999 --parallel 1 --cache-ram 0 \
      --no-mmproj -c 8192 --port 8081 --reasoning off
    ;;
  judge-think)  # same 12B judge with thinking on (M05.3 judge comparison), port 8081, needs the whole GPU
                # thinking goes to message.reasoning_content; DeepEval reads only message.content
                # --reasoning-budget 2048 = at most 2048 thinking tokens per call (KB + prompt ~2k tokens, -c 8192)
    llama-server.exe $PIN -hf google/gemma-4-12B-it-qat-q4_0-gguf:Q4_0 -fa on --jinja \
      --temp 0 -ngl 999 --parallel 1 --cache-ram 0 \
      --no-mmproj -c 8192 --port 8081 --reasoning on --reasoning-budget 2048
    ;;
  judge-shared)  # same 12B judge, but only 24 layers on the GPU, so it fits next to sut (M05.2+)
                 # sut + judge-shared = 7356 MiB VRAM; judge ~25 s per G-Eval case (vs ~7 s on full GPU)
    llama-server.exe $PIN -hf google/gemma-4-12B-it-qat-q4_0-gguf:Q4_0 -fa on --jinja \
      --temp 0 -ngl 24 --parallel 1 --cache-ram 0 \
      --no-mmproj -c 8192 --port 8081 --reasoning off
    ;;
  embed)  # nomic-embed-text v1.5, embeddings, port 8082
    llama-server.exe $PIN -hf nomic-ai/nomic-embed-text-v1.5-GGUF:Q8_0 -ngl 999 \
      --embedding --port 8082
    ;;
  stop)   # Ctrl+C from WSL often does not reach the Windows process; this stops all servers
    taskkill.exe /IM llama-server.exe /F
    ;;
  *)
    echo "Usage: $0 sut|sut-e2b|judge|judge-think|judge-shared|embed|stop" >&2
    exit 1
    ;;
esac
