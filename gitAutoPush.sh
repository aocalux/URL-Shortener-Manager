#!/usr/bin/env bash

REPO_DIR="/Users/pri/Documents/GitHub/go.juliapri.pink"
REMOTE="origin"

COMMIT_INTERVAL=20
SYNC_INTERVAL=900

LAST_SYNC=0

cd "$REPO_DIR" || exit 1

while true; do
    BRANCH=$(git branch --show-current)
    NOW=$(date +%s)

    if [[ -z "$BRANCH" ]]; then
        echo "No active branch."
        exit 1
    fi

    # Commit local changes.
    if [[ -n "$(git status --porcelain)" ]]; then
        git add -A && \
        git commit -m "Automatic commit: $(date '+%Y-%m-%d %H:%M:%S')" \
            || exit 1
    fi

    # Synchronise with the remote at the slower interval.
    if (( NOW - LAST_SYNC >= SYNC_INTERVAL )); then
        if git fetch "$REMOTE"; then
            git rebase "$REMOTE/$BRANCH" || exit 1
            LAST_SYNC=$(date +%s)
        else
            echo "Fetch failed. Retrying later."
        fi
    fi

    # Push unpublished local commits.
    if ! git merge-base --is-ancestor HEAD "$REMOTE/$BRANCH"; then
        git push "$REMOTE" "$BRANCH"
    fi

    echo "checked..."

    sleep "$COMMIT_INTERVAL"
done