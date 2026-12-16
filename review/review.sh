#!/bin/bash

# 1. Exit immediately if any command (including any command in a pipeline) fails
set -eo pipefail

# 2. Check if a PR number was provided as an argument
if [ -z "$1" ]; then
    echo "❌ Error: Please provide a Pull Request number."
    echo "Usage: $0 <PR_NUMBER>"
    echo "Example: $0 1"
    exit 1
fi

PR_NUMBER=$1

# 3. Locate and load the .env file dynamically relative to the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"

if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
else
    echo "❌ Error: .env file not found at $ENV_FILE"
    echo "Please create a .env file containing: GH_REPO=\"owner/repo\""
    exit 1
fi

# 4. Verify that GH_REPO is set
if [ -z "$GH_REPO" ]; then
    echo "❌ Error: GH_REPO variable is missing or empty inside your .env file."
    exit 1
fi

# 5. Verify the review prompt file exists
PROMPT_FILE="$SCRIPT_DIR/review-prompt.md"

if [ ! -f "$PROMPT_FILE" ]; then
    echo "❌ Error: Prompt file not found at $PROMPT_FILE"
    exit 1
fi

# 6. Create a per-PR folder (e.g. pr1, pr2) to hold the diff and review
PR_DIR="$SCRIPT_DIR/pr$PR_NUMBER"
mkdir -p "$PR_DIR"

DIFF_FILE="$PR_DIR/pr$PR_NUMBER.diff"
REVIEW_FILE="$PR_DIR/review.md"

echo "🔄 Fetching diff for PR #$PR_NUMBER from $GH_REPO..."

# 7. Download the remote PR diff into the PR folder
gh pr diff "$PR_NUMBER" --repo "$GH_REPO" > "$DIFF_FILE"

echo "🧠 Submitting diff to Claude Code for evaluation..."
echo "--------------------------------------------------"

# 8. Execute the single-shot Claude Code review, printing the result and saving it to review.md
claude -p "$(cat "$PROMPT_FILE")
$(cat "$DIFF_FILE")" | tee "$REVIEW_FILE"

echo "--------------------------------------------------"
echo "✅ Diff saved to $DIFF_FILE"
echo "✅ Review saved to $REVIEW_FILE"
