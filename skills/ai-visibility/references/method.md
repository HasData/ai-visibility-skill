# How AI Visibility reads the answers

Everything below is what `scripts/visibility.py` does; the numbers in the output come from these rules only.

## The questions

- With `--category "website analytics tool"` the check asks three questions:
  "What is the best website analytics tool?", "What is the best website analytics tool for a small
  business?" and "Which website analytics tool do you recommend and why?".
- With `--prompts "a|b|c"` it asks those instead, up to `--max-prompts` (default 5).
- `ai-buyer-questions` suggests questions from Google: "People also ask", related searches and Google Trends
  related queries for the last 12 months. It keeps the ones with buying words, "best", "top", "recommend",
  "alternatives" and "vs" first, then "which" and "compare", then "free", and drops those that share less
  than half of the category's words.

## The engines

Each question goes to every engine through a HasData API, one request at a time:

| Engine | HasData API | Sent | Read |
|---|---|---|---|
| ChatGPT | ChatGPT Scraper API, `/scrape/chatgpt/chat` | the question | the answer and its sources |
| Gemini | Google Gemini Scraper API, `/scrape/gemini/chat` | the question, `hl` such as `en-US` | the answer and its sources |
| Google AI Mode | Google AI Mode API, `/scrape/google/ai-mode` | the question, `gl`, `hl` | text blocks and references |
| Google AI Overview | Google SERP API, `/scrape/google/serp`, then `/scrape/google/ai-overview` when Google loads the overview separately | the question, `gl`, `hl` | the overview's text blocks and references, plus the classic results |

Google does not show an AI Overview for every question. Such an answer is counted as "not shown" and left
out of the totals, never as "not named".

## Names

- **The brand** is found by whole-word, case-insensitive match of the brand, every `--alias`, and the
  `--domain`. "Plausible" matches "Plausible Analytics" but not "implausible".
- **Candidate names** are what an answer presents as options: bold text, table first cells and headings in
  ChatGPT and Gemini answers; list-item titles, highlighted words and list items shaped like "Best for
  privacy: Matomo — ..." or "Matomo — ..." in Google's AI answers. "Hotjar or Crazy Egg" and
  "Mixpanel / Amplitude" give two names. Each is cut at a dash, colon, bracket or comma, version tails are
  dropped ("Google Analytics 4" becomes "Google Analytics"), and headings are filtered out: generic words
  ("Pricing", "Best for", "SaaS"), phrases with a lowercase word ("Monthly traffic volume"), and phrases that
  start with a verb or "best", "top", "why".
- **Competitors** are candidate names listed as an option in at least two answers (one, when the check has
  fewer than four answers). A name mentioned only in passing, such as "integrates with Google Ads", does not
  become a competitor. Names inside one another are merged into the shorter one. `--competitors` replaces
  the whole list.

## Numbers

- **Named by N of M engines**: engines with at least one answer naming the brand, out of engines that showed
  an answer.
- **In N of M answers**: answers naming the brand, out of answers shown.
- **Position**: the brand's place when the brand and the competitors are ordered by where each first appears
  in the answer text. Average position is over the answers that name the brand.
- **Your site in sources**: the brand's domain is among the pages the engine returned with the answer. For
  ChatGPT that list holds every page its web search read, not only the ones it quotes.
- **Sources the engines cite**: each domain counts once per answer; the table ranks by the number of engines,
  then answers.
- **Google's classic results**: where the domain ranks among the organic results on the same Google page
  that carried the AI Overview.
- **Where you are missing**: every shown answer without the brand, with the first names it gives and the first
  three domains it cites.

## Citation gaps

`ai-citation-gaps` takes the answers that did not name the brand, collects the pages they cite (except the
brand's own site), and opens the ones cited by the most engines first through the HasData Web Scraping API
(text output, no JavaScript rendering, datacenter proxy, 1 credit each). For each page it reports whether
the text names the brand or its domain and which competitors it names. A page whose title names a
competitor on that competitor's own domain is marked as the competitor's own page. A page that cannot be
opened is reported as such, never as a gap.

## History

Every live check is saved as JSON in `~/.ai-visibility/runs/<brand>/`: the answers, the names each answer
listed and its sources. `ai-visibility-history` counts all of them again with the current rules
(competitors, positions), so older checks are compared the same way as new ones, and lists the names that
entered or left the top three of any answer between the last two checks. `ai-citation-gaps` recounts the
latest check the same way.

## Limits

- AI answers change between runs, even minutes apart. One check is a snapshot; `--samples 3` asks every
  question three times and counts all answers.
- Names are matched by spelling. Add `--alias` for other spellings and `--competitors` when the automatic list
  misses or mislabels a name.
- ChatGPT takes no country; `--country` changes Google's engines and Gemini's language only.
- Answers are cached for the day, so a repeated check on the same day costs nothing and returns the same
  answers.
