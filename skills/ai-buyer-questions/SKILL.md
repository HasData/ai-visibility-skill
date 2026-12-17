---
name: ai-buyer-questions
description: Find the questions buyers really ask about a product category - Google's "People also ask", related searches and the top or rising Google Trends searches - and pick the buying-intent ones ("best", "alternatives", "which", "free") to test in an AI visibility check. Use for "what do people ask about X", "which prompts should we track", "prompt ideas for GEO", "buyer questions for my category".
license: MIT
---

# ai-buyer-questions

Uses the engine of the `ai-visibility` skill next to this one:
`../ai-visibility/scripts/visibility.py` (in Claude Code: `${CLAUDE_SKILL_DIR}/../ai-visibility/scripts/visibility.py`).
If that folder is missing, install the whole pack: `npx skills add hasdata/ai-visibility-skill`.

1. Take the category as 2 to 5 words, the way a buyer types it ("website analytics tool").
2. Run `python3 visibility.py prompts "the category"`. Add `--country` / `--language` for another market,
   `--demo` for the recorded "website analytics tool" example.
3. Show the lists as printed. The last line is a ready `check` command with up to three buying-intent
   questions; offer to run it for the user's brand (it costs 120 to 150 credits, see `ai-visibility`).
   Questions that name one product ("Is Google Analytics still free?") are better left out of a brand check.

Cost: 2 requests, 20 credits (a Google search and Google Trends). Cached for the day.

Rules for showing results: see the `ai-visibility` skill, "Presenting results".
