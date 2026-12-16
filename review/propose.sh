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

# 3. Locate the PR folder and its files relative to the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PR_DIR="$SCRIPT_DIR/pr$PR_NUMBER"
REVIEW_FILE="$PR_DIR/review.md"
DIFF_FILE="$PR_DIR/pr$PR_NUMBER.diff"
PROPOSAL_FILE="$PR_DIR/proposal.md"
PROMPT_FILE="$SCRIPT_DIR/propose-prompt.md"

if [ ! -f "$REVIEW_FILE" ]; then
    echo "❌ Error: Review file not found at $REVIEW_FILE"
    echo "Run ./review.sh $PR_NUMBER first."
    exit 1
fi

if [ ! -f "$PROMPT_FILE" ]; then
    echo "❌ Error: Prompt file not found at $PROMPT_FILE"
    exit 1
fi

# 4. Extract the score from the "**Score:** NN/100" line
SCORE=$(grep -m1 '\*\*Score:\*\*' "$REVIEW_FILE" | grep -oE '[0-9]+' | head -1 || true)

if [ -z "$SCORE" ] || [ "$SCORE" -gt 100 ]; then
    echo "❌ Error: Could not read a valid score (0-100) from $REVIEW_FILE"
    exit 1
fi

# 5. Map the score to an action
#    80-100: merge | 60-79: review | 40-59: pair review | 0-39: stop
if [ "$SCORE" -ge 80 ]; then
    ACTION="✅ MERGE"
    ACTION_NOTE="Safe to merge. Address the improvements below in a follow-up if desired."
elif [ "$SCORE" -ge 60 ]; then
    ACTION="🔍 REVIEW"
    ACTION_NOTE="Needs a standard human review before merging."
elif [ "$SCORE" -ge 40 ]; then
    ACTION="👥 PAIR REVIEW"
    ACTION_NOTE="Needs a pair review session with the author before merging."
else
    ACTION="⛔ STOP"
    ACTION_NOTE="Do not merge. The fixes below must be resolved first."
fi

echo "📊 PR #$PR_NUMBER scored $SCORE/100 → $ACTION"

# 6. Build the context for Claude: the review, plus the diff if it is available
CONTEXT="### Review
$(cat "$REVIEW_FILE")"

if [ -f "$DIFF_FILE" ]; then
    CONTEXT="$CONTEXT

### Diff
$(cat "$DIFF_FILE")"
else
    echo "⚠️  Diff not found at $DIFF_FILE, generating proposals from the review only."
fi

echo "🧠 Asking Claude Code for findings and proposals..."
echo "--------------------------------------------------"

# 7. Write the header, then append Claude's findings, printing everything as it goes
{
    echo "# 📝 PR #$PR_NUMBER Proposal"
    echo
    echo "**Score:** $SCORE/100"
    echo
    echo "## Action: $ACTION"
    echo "$ACTION_NOTE"
    echo
    echo "---"
    echo
} | tee "$PROPOSAL_FILE"

claude -p "$(cat "$PROMPT_FILE")
$CONTEXT" | tee -a "$PROPOSAL_FILE"

echo "--------------------------------------------------"
echo "✅ Proposal saved to $PROPOSAL_FILE"
