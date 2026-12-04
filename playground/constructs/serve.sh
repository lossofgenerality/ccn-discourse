#!/usr/bin/env bash
# Convert the voice adapters to GGUF and serve one base model with all of them.
# Usage: serve.sh <hf_base_dir> <base.gguf> <adapters_dir> <llama.cpp_dir> [port]
# Adapters are loaded in alphabetical order (mochi=0, onigiri=1 ...) and start
# switched off; creature.py switches one on per request.
# Last updated: 2026-12-04 · © Computational Classnotes · CC BY-NC-SA 4.0
set -euo pipefail
HF=$1; BASE=$2; ADAPTERS=$3; LLAMA=$4; PORT=${5:-8080}
args=()
for d in $(ls -d "$ADAPTERS"/*/ | sort); do
  name=$(basename "$d")
  out="$ADAPTERS/$name.gguf"
  [ -f "$out" ] || python "$LLAMA/convert_lora_to_gguf.py" --base "$HF" --outfile "$out" --outtype f16 "$d"
  args+=(--lora "$out")
  echo "adapter $name -> $out"
done
exec "$LLAMA/build/bin/llama-server" -m "$BASE" "${args[@]}" --lora-init-without-apply \
  --host 127.0.0.1 --port "$PORT" -c 4096 -t "$(nproc)"
