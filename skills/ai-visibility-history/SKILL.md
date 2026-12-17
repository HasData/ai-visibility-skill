---
name: ai-visibility-history
description: Track how your brand's AI visibility moves over time - engines naming you, answers naming you and average position in every saved check, plus which competitors entered or left the top three since the check before. Use for "is our AI visibility improving", "compare with last week", "AI visibility trend", "did anything change in ChatGPT's answers".
license: MIT
---

# ai-visibility-history

Uses the engine of the `ai-visibility` skill next to this one:
`../ai-visibility/scripts/visibility.py` (in Claude Code: `${CLAUDE_SKILL_DIR}/../ai-visibility/scripts/visibility.py`).
If that folder is missing, install the whole pack: `npx skills add hasdata/ai-visibility-skill`.

1. Run `python3 visibility.py history "Brand"` (`--demo` for the recorded Plausible check).
2. Show the table as printed. Every saved check is read again with the same rules, so the rows compare
   fairly; a row only means something next to rows that asked the same questions on the same engines.
3. With one check saved, offer to run `ai-visibility` again later with the same questions. Answers are
   cached for the day, so a second check on the same day repeats the first; a week apart is a good rhythm.

Cost: none. It reads the checks saved in `~/.ai-visibility/runs/` (set `AI_VISIBILITY_HOME` to move them).

Rules for showing results: see the `ai-visibility` skill, "Presenting results".
