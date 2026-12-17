#!/bin/sh
# Run from the trusted repository root. Input is a unified patch on stdin.
set -eu
root=$(pwd)
workspace="$root/../Delivery"
python="$workspace/review-env/bin/python"
home="$workspace/ollama-home"
test -x "$python" && test -d "$home/models" || { echo "Install the isolated reviewer first" >&2; exit 1; }
export OLLAMA_HOST=127.0.0.1:19347
if curl -s --max-time 2 "http://$OLLAMA_HOST/" >/dev/null; then
    echo "Review port occupied. Refusing to reuse another service." >&2
    exit 1
fi
env -i PATH="$PATH" HOME="$home" OLLAMA_HOST="$OLLAMA_HOST" OLLAMA_MODELS="$home/models" OLLAMA_NO_CLOUD=1 ollama serve >"$home/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
trap 'exit 1' INT TERM HUP
for i in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 "$pid"
    if curl -fs --max-time 1 "http://$OLLAMA_HOST/api/tags" | grep -q 'qwen2.5-coder:0.5b'; then
        kill -0 "$pid"
        env -i PATH=/usr/bin:/bin HOME="$workspace/sdk-home" "$python" -I maintenance/local_review.py
        exit 0
    fi
    sleep 1
done
echo "Local reviewer did not become ready" >&2
exit 1
