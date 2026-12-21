#!/usr/bin/env bash

REPO_DIR="/Users/pri/Documents/GitHub/go.juliapri.pink"
INTERVAL=20 # Seconds

cd "$REPO_DIR" || exit 1

while true; do
    if [[ -n "$(git status --porcelain)" ]]; then
        echo "[$(date)] Changes detected."

        git add -A && \
        git commit -m "Automatic commit: $(date '+%Y-%m-%d %H:%M:%S')"
        git push
    fi

    # Also retries pushing previously unpushed commits.
    echo "checked..."

    sleep "$INTERVAL"
done