# Full example output

Real HasData answers recorded on December 16, 2026 (US, English). Every block below is what the demo prints:
run the same commands with `--demo` to reproduce it.

## `/ai-visibility Plausible`

```
python3 skills/ai-visibility/scripts/visibility.py check "Plausible" --category "website analytics tool" --domain plausible.io
```

### AI visibility · Plausible · "website analytics tool"
US · en · Dec 16, 2026 · 3 questions × 4 engines · demo data, 0 credits

**Named by 4 of 4 engines** · in 10 of 12 answers · average position 2.7
Google's classic results: plausible.io is not on the first page (9 results) for these questions

| Engine | Named | Position | Your site in sources |
|---|---|---|---|
| ChatGPT | 3/3 | #5, #3, #6 | yes |
| Gemini | 3/3 | #2, #2, #1 | yes |
| Google AI Mode | 2/3 | #2, —, #1 | no |
| Google AI Overview | 2/3 | #2, —, #3 | no |

#### Who AI recommends

| Brand | Engines | Answers | Average position |
|---|---|---|---|
| Google Analytics | 4/4 | 12/12 | 1.3 |
| **Plausible** | 4/4 | 10/12 | 2.7 |
| Matomo | 4/4 | 10/12 | 4.4 |
| Microsoft Clarity | 4/4 | 9/12 | 3.8 |
| Google Search Console | 4/4 | 8/12 | 5.9 |
| Hotjar | 4/4 | 7/12 | 5.3 |
| Mixpanel | 3/4 | 5/12 | 4.6 |
| PostHog | 3/4 | 5/12 | 4.8 |
| Amplitude | 3/4 | 5/12 | 5.4 |
| Fathom Analytics | 3/4 | 3/12 | 5.3 |

#### Sources the engines cite

| Source | Answers | Engines |
|---|---|---|
| marketingplatform.google.com | 7 | ChatGPT, Google AI Mode, Google AI Overview |
| leadfeeder.com | 3 | Gemini, Google AI Mode, Google AI Overview |
| plausible.io (your site) | 5 | ChatGPT, Gemini |
| parse.ly | 3 | Google AI Mode, Google AI Overview |
| technologychecker.io | 2 | Google AI Mode, Google AI Overview |
| youtube.com | 2 | Google AI Mode, Google AI Overview |
| webnode.com | 2 | Google AI Mode, Google AI Overview |
| itserva.com | 3 | ChatGPT |

#### Where you are missing

- **Google AI Mode** · "What is the best website analytics tool for a small business?" → names Google Analytics, Hotjar, Amplitude, Adobe Analytics; cites marketingplatform.google.com, webnode.com, parse.ly
- **Google AI Overview** · "What is the best website analytics tool for a small business?" → names Google Analytics, Google Search Console, Hotjar, Crazy Egg; cites marketingplatform.google.com, webnode.com, developers.google.com

---
AI answers change from one run to the next. For steadier numbers use --samples 3. Next: `citations` checks which of the cited pages list your competitors but not you.

## `/ai-citation-gaps Plausible`

### Pages the engines cite where Plausible is missing
From the check of 2026-12-16 · demo data, 0 credits

**1 of 2 third-party pages opened leave Plausible out.**
Getting onto these pages is the most direct way into the answers that cite them.

- [9 Types of Web Analytics Tools—And How to Know Which Ones You Really Need | Parse.ly](https://www.parse.ly/web-analytics-software-tools/) · lists Adobe Analytics, Amplitude, Crazy Egg, Google Analytics, Hotjar, Matomo, Mixpanel · not Plausible · cited by Google AI Mode
- [Website & Digital Analytics Tools for Small Business - Webnode](https://www.webnode.com/blog/website-analytics-tools/) · already mentions Plausible
- [Analytics Tools & Solutions for Your Business - Google Analytics](https://marketingplatform.google.com/about/analytics/) · Google Analytics's own page
- [Google Analytics for websites](https://developers.google.com/analytics/devguides/collection/ga4/web) · Google Analytics's own page

## `/ai-buyer-questions website analytics tool`

### Buyer questions · "website analytics tool"
US · en · Dec 16, 2026 · demo data, 0 credits

#### People also ask (Google)

- Which tool is used for website analytics?
- Can ChatGPT analyse websites?
- Is Google Analytics still free?
- Can I see website analytics for free?

#### Related searches

- Website analytics tool free
- Google Analytics
- Website analytics tool online
- Best website analytics tool
- Website analytics tools list
- Google Analytics tools
- Google Analytics website traffic check
- Best free website analytics tools

#### Top searches (Google Trends, 12 months)

- best website analytics tool
- google analytics
- free website analytics tool
- best seo tool

---
Use them in a check:
`visibility.py check "<brand>" --prompts "Best website analytics tool|Best free website analytics tools|Which tool is used for website analytics?"`
