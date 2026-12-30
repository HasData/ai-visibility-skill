<p align="center">
  <img src="docs/ai-visibility.gif" width="100%" alt="AI Visibility asks ChatGPT, Gemini, Google AI Mode and AI Overview which website analytics tool to pick: Plausible is named in 10 of 12 answers, Google's AI leaves it out for a small business, and the page AI Mode cites lists seven rivals but not Plausible">
</p>
<p align="center"><sub>Real answers recorded through HasData on December 16, 2026. <a href="docs/ai-visibility.mp4">With sound (MP4)</a></sub></p>

<h1 align="center">AI Visibility</h1>

<p align="center"><b>Does ChatGPT recommend your brand? Ask ChatGPT, Gemini, Google AI Mode and AI Overviews in one command.</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-22c55e" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/dependencies-none-0f172a" alt="No dependencies">
  <img src="https://img.shields.io/badge/Agent%20Skills-Claude%20Code%20%C2%B7%20Cursor%20%C2%B7%20Codex-f59e0b" alt="Agent Skills">
</p>

SEO tools tell you where you rank on Google. AI Visibility tells you whether the AI answers name you at all,
in what place, who they name instead, and which pages they trust. It is a free AI visibility tracker (GEO,
AEO, LLM SEO) that runs inside your agent: it asks the AI apps the questions your buyers ask, live, through
[HasData](https://hasdata.com) APIs, and reads the answers and their sources. No dashboard subscription, no
browser automation on your machine, no logins.

## A real example

On December 16, 2026 we asked the four engines which website analytics tool to pick, and looked for
Plausible. Plausible is in **10 of 12 answers**, on every engine. But ask Google's AI for the best tool
*for a small business* and it is gone: AI Mode and AI Overview name Google Analytics and Hotjar instead.
One of the pages AI Mode cites for that answer, Parse.ly's list of web analytics tools, names seven of
Plausible's competitors and not Plausible.

```
/ai-visibility Plausible

Named by 4 of 4 engines · in 10 of 12 answers · average position 2.7

| Engine             | Named | Position   | Your site in sources |
|--------------------|-------|------------|----------------------|
| ChatGPT            | 3/3   | #5, #3, #6 | yes                  |
| Gemini             | 3/3   | #2, #2, #1 | yes                  |
| Google AI Mode     | 2/3   | #2, —, #1  | no                   |
| Google AI Overview | 2/3   | #2, —, #3  | no                   |

## Where you are missing

- Google AI Mode · "What is the best website analytics tool for a small business?"
  → names Google Analytics, Hotjar, Amplitude, Adobe Analytics; cites marketingplatform.google.com, webnode.com, parse.ly
- Google AI Overview · "What is the best website analytics tool for a small business?"
  → names Google Analytics, Google Search Console, Hotjar, Crazy Egg; cites marketingplatform.google.com, ...

/ai-citation-gaps Plausible

- 9 Types of Web Analytics Tools | Parse.ly · lists Adobe Analytics, Amplitude, Crazy Egg, Google Analytics,
  Hotjar, Matomo, Mixpanel · not Plausible · cited by Google AI Mode
- Website & Digital Analytics Tools for Small Business - Webnode · already mentions Plausible
```

…plus who the AI recommends overall and the sources every engine leans on. Full output:
[docs/example.md](docs/example.md).

## Try it in ten seconds, without a key

```bash
git clone https://github.com/HasData/ai-visibility-skill && cd ai-visibility-skill
python3 skills/ai-visibility/scripts/visibility.py check --demo
```

On Windows the command is `python` instead of `python3`. The demo replays the real answers behind the example
above. Check any other analytics brand against the same answers:
`check "Matomo" --category "website analytics tool" --demo`. Nothing to install, no key, no credits.

## Install

```bash
npx skills add hasdata/ai-visibility-skill
```

Then, in your agent:

```
/ai-visibility Plausible
```

or just ask: *"Does ChatGPT recommend Plausible for website analytics? Who does it name instead?"*
The agent works out the category and your domain, says what it will run and what it costs, and runs it.

<details>
<summary>Claude Code plugin, and other agents</summary>

```
/plugin marketplace add https://github.com/HasData/ai-visibility-skill
/plugin install ai-visibility@hasdata-ai-visibility
```

Commands then show up as `/ai-visibility:ai-visibility` and so on. For any other agent, clone the repo and
point it at `skills/`. Each command is a folder with a `SKILL.md`; all of them use the engine in
`skills/ai-visibility/scripts/visibility.py`, so keep the folders together.

Without an agent, the engine is a plain command line tool:

```bash
python3 skills/ai-visibility/scripts/visibility.py check "Plausible" --category "website analytics tool" --domain plausible.io
```
</details>

## Commands

| Command | What you get |
|---|---|
| `/ai-visibility <brand>` | Whether ChatGPT, Gemini, Google AI Mode and AI Overview name you for three buyer questions in your category, at what position, whether your site is among their sources, who they recommend, which sites they cite, and every answer you are missing from. Your own questions with `--prompts` |
| `/ai-buyer-questions <category>` | The questions buyers search for (Google's "People also ask", related searches, Google Trends), with the buying-intent ones ready to check |
| `/ai-citation-gaps <brand>` | The pages the engines cite where you are missing, opened and read: which list your competitors but not you |
| `/ai-visibility-history <brand>` | How engines naming you, answers naming you and your position moved between checks, and who entered or left the top three |

Every command takes `--demo` and runs on the answers recorded on December 16, 2026, with no key.

## HasData key and credits

Live answers need a HasData API key. The free plan gives **1,000 credits a month with no card**
([pricing](https://hasdata.com/prices)), and only successful requests are charged.

| Run | Credits |
|---|---|
| `/ai-visibility`: 3 questions × 4 engines | 120 to 150 |
| The same with `--samples 3` (each question asked three times) | 360 to 450 |
| `/ai-visibility` with `--engines chatgpt,gemini` | 60 |
| Running it again the same day | 0, it reads the day's cache |
| `/ai-buyer-questions` | 20 |
| `/ai-citation-gaps` | 1 per page, 5 pages by default |
| `/ai-visibility-history` | 0 |

So the free plan covers six to eight full checks a month, or a weekly check with room for the rest.

1. Sign up at [app.hasdata.com](https://app.hasdata.com/sign-up) and copy your API key.
2. Put it in your shell, not in a file inside the repo: `export HASDATA_API_KEY="your-key"`.
3. Ask your agent: `/ai-visibility <your brand>`.

## How it reads the answers

- **Named** means your brand, an alias you give (`--alias`) or your domain appears in the answer.
- **Competitors** are the names at least two answers list as options: list items, bold leads, table rows.
  A name mentioned in passing ("integrates with Google Ads") is not a competitor. `--competitors` sets the
  list yourself.
- **Position** is the order in which you and those competitors first appear in an answer.
- **Sources** count once per answer and rank by how many engines use them.
- **Answers change from run to run.** One check is a snapshot; `--samples 3` asks each question three times.
  An engine that failed is reported as failed, and a question with no AI Overview as "no answer shown",
  never as "not named".

Every rule: [`skills/ai-visibility/references/method.md`](skills/ai-visibility/references/method.md).

## Data sources

All through [HasData](https://hasdata.com) APIs:

| API | What AI Visibility takes from it | Docs |
|---|---|---|
| [ChatGPT Scraper API](https://hasdata.com/apis/chatgpt-api) | ChatGPT's answer and the pages it read | [docs](https://docs.hasdata.com/apis/chatgpt/chat) |
| [Google Gemini API](https://hasdata.com/apis/google-gemini-api) | Gemini's answer and its sources | [docs](https://docs.hasdata.com/apis/gemini/chat) |
| [Google AI Mode API](https://hasdata.com/apis/google-ai-mode-api) | the AI Mode answer and its references | [docs](https://docs.hasdata.com/apis/google-ai-mode/quickstart) |
| [Google SERP API](https://hasdata.com/apis/google-serp-api) | the AI Overview and its references, your classic rank, "People also ask" | [docs](https://docs.hasdata.com/apis/google-serp/ai-overview) |
| [Google Trends API](https://hasdata.com/apis/google-trends-api) | top and rising searches for the category | [docs](https://docs.hasdata.com/apis/google-trends/search) |
| [Web Scraping API](https://hasdata.com/apis/web-scraping-api) | the text of cited pages, for citation gaps | [docs](https://docs.hasdata.com/apis/web-scraping-api/quickstart) |

## What it sends and stores

- Requests go only to `api.hasdata.com`: your questions, country and language, the URLs of cited pages for
  `/ai-citation-gaps`, and your key in a header. No other APIs, no telemetry, no hooks, nothing posted
  anywhere.
- The key is read from `HASDATA_API_KEY`. It is never printed or written to disk.
- Local files live in `~/.ai-visibility/` (set `AI_VISIBILITY_HOME` to move them): the day's response cache
  and your saved checks, which `/ai-visibility-history` compares. Delete the folder to start over.
- Output carries brand names, domains, page titles and links. It never collects data about people.

## Requirements

Python 3.9 or newer, standard library only.

## License

MIT.

Built by [HasData](https://hasdata.com), a cloud platform for extracting public web data. More skills for
your agent: [hasdata.com/integrations/agent-skills](https://hasdata.com/integrations/agent-skills) and
[HasData/agent-skills](https://github.com/HasData/agent-skills).
