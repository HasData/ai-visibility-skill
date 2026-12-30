#!/usr/bin/env python3
"""AI Visibility: does ChatGPT, Gemini, Google AI Mode or Google's AI Overview name your brand, and who do they
recommend instead? Every answer comes from HasData APIs: the apps' own answers with their web sources.

Python 3.9+, standard library only. Reads the key from HASDATA_API_KEY and never prints or stores it.

    python visibility.py check "Plausible" --category "website analytics tool" --domain plausible.io
    python visibility.py prompts "website analytics tool"
    python visibility.py citations "Plausible"
    python visibility.py history "Plausible"

Add --demo to run on recorded responses without a key, --json for machine-readable output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"
API = "https://api.hasdata.com"
HERE = Path(__file__).resolve().parent
DEMO_DIR = HERE.parent / "demo"
HOME = Path(os.environ.get("AI_VISIBILITY_HOME") or (Path.home() / ".ai-visibility"))
NOW = datetime.now(timezone.utc)

# The engines, one line each. Add one here when HasData serves it reliably.
ENGINES = ["chatgpt", "gemini", "aimode", "aioverview"]
ENGINE_NAMES = {"chatgpt": "ChatGPT", "gemini": "Gemini", "aimode": "Google AI Mode", "aioverview": "Google AI Overview"}
CREDITS = {"chatgpt": 10, "gemini": 10, "aimode": 10, "serp": 10, "aioverview_fetch": 10, "trends": 10, "web": 1}
PATHS = {"chatgpt": "/scrape/chatgpt/chat", "gemini": "/scrape/gemini/chat", "aimode": "/scrape/google/ai-mode",
         "serp": "/scrape/google/serp", "aioverview_fetch": "/scrape/google/ai-overview",
         "trends": "/scrape/google-trends/search", "web": "/scrape/web"}

# Words that head a section or a table rather than name a product
GENERIC = set("""
best top key quick main our my the a an why how what which when where who option options alternative alternatives
feature features pricing price prices pros cons verdict summary recommendation recommendations conclusion overview
comparison compare bottom line note notes tip tips tools tool software platform platforms solution solutions free paid
plan plans use case cases best for good for great for ideal for choose choosing starting point step steps example
privacy focused privacy-focused all-round all round general traffic small business enterprise teams team users user
open source self-hosted hosted cloud budget beginners advanced developers marketing ecommerce e-commerce websites
website sites site product products analytics option: summary: important caveat caveats final thoughts my take
trade-off trade-offs tradeoff tradeoffs best-for limitations limitation downsides downside strengths strength verdict:
saas b2b b2c smb smbs seo ppc api apis ux ui kpi kpis roi gdpr ccpa hipaa crm cms app apps web mobile
""".split())


class VisError(Exception):
    pass


# --------------------------------------------------------------------------- storage

def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "brand"


def sig_file(kind: str, params: dict) -> str:
    sig = kind + "?" + urllib.parse.urlencode(sorted((k, str(v)) for k, v in params.items()))
    return f"{kind}-{hashlib.sha1(sig.encode()).hexdigest()[:12]}.json"


# --------------------------------------------------------------------------- HTTP

class Client:
    """One request at a time. Answers are cached for the day; a repeated sample asks again."""

    def __init__(self, demo: bool = False):
        self.demo = demo
        self.key = os.environ.get("HASDATA_API_KEY", "").strip()
        self.calls, self.credits, self.cached = 0, 0, 0

    def need_key(self):
        if not self.demo and not self.key:
            raise VisError("HASDATA_API_KEY is not set.\n"
                           "Get a key at https://app.hasdata.com/sign-up (the free plan gives 1,000 credits a month, no card),\n"
                           "then: export HASDATA_API_KEY=\"your-key\"\nOr try the recorded demo first: add --demo.")

    def get(self, kind: str, params: dict, sample: int = 0, body: dict | None = None):
        """(data, error). `sample` > 0 makes a fresh request for the same question."""
        cache_params = dict(params, **({"_sample": sample} if sample else {}))
        name = sig_file(kind, cache_params)
        if self.demo:
            data = load_json(DEMO_DIR / "responses" / name, None)
            if data is None:
                raise VisError(demo_scope())
            self.cached += 1
            return data, None
        path = HOME / "cache" / NOW.strftime("%Y-%m-%d") / name
        data = load_json(path, None)
        if data is not None:
            self.cached += 1
            return data, None
        self.need_key()
        data, err = self._request(PATHS[kind], params, body)
        if err is None:
            self.calls += 1
            self.credits += CREDITS[kind]
            save_json(path, data)
        return data, err

    def _request(self, path, params, body):
        if body is not None:
            req = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST",
                                         headers={"x-api-key": self.key, "Content-Type": "application/json"})
        else:
            req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params),
                                         headers={"x-api-key": self.key, "User-Agent": f"ai-visibility-skill/{VERSION}"})
        last = ""
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    raw = r.read() or b"{}"
                    try:
                        return json.loads(raw), None
                    except ValueError:      # the Web Scraping API answers a single text format as plain text
                        return {"text": raw.decode("utf-8", "replace")}, None
            except urllib.error.HTTPError as e:
                detail = re.sub(r"\s+", " ", e.read()[:200].decode("utf-8", "replace"))
                if e.code == 401:
                    return None, "HTTP 401: the API key was rejected"
                last = f"HTTP {e.code}: {detail}"
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(4 * (attempt + 1))
                    continue
                return None, last
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last = f"network error: {getattr(e, 'reason', e)}"
                if attempt < 2:
                    time.sleep(4)
                    continue
        return None, last


def demo_scope() -> str:
    meta = load_json(DEMO_DIR / "meta.json", {})
    return (f"The demo recording covers: check <any brand> --category \"{meta.get('category', '')}\", "
            f"prompts \"{meta.get('category', '')}\", and citations and history for \"{meta.get('brand', '')}\". "
            "This run asks for something else.\nSet HASDATA_API_KEY and drop --demo for live answers.")


def demo_runs(brand):
    """The checks saved with the demo recording; only for the recorded brand."""
    if slug(brand) != slug(load_json(DEMO_DIR / "meta.json", {}).get("brand", "")):
        raise VisError(demo_scope())
    return [r for r in (load_json(p, None) for p in sorted((DEMO_DIR / "runs").glob("*.json"))) if r]


# --------------------------------------------------------------------------- answers

def domain_of(url: str) -> str:
    host = urllib.parse.urlsplit(url or "").netloc.lower()
    return re.sub(r"^(www|m)\.", "", host)


def walk_text(node, out: list, names: list):
    """Flatten AI Mode / AI Overview text blocks in reading order; collect list-item headings as candidate names."""
    if isinstance(node, dict):
        hl = node.get("snippetHighlightedWords") or []
        if node.get("title"):
            out.append(str(node["title"]))
            names.append(str(node["title"]))
        if node.get("snippet"):
            snip = str(node["snippet"])
            out.append(snip)
            names.extend(str(h) for h in hl)
            # "Best for privacy: Matomo — Open source..." and "Matomo — Open source..." list items
            m = re.match(r"^(?:[^:—–\n]{2,60}:\s*)?([^:—–\n]{2,60}?)\s+[—–]\s", snip)
            if m:
                names.append(m.group(1))
        for k in ("list", "textBlocks", "table", "rows", "cells", "items"):
            if k in node:
                walk_text(node[k], out, names)
    elif isinstance(node, list):
        for x in node:
            walk_text(x, out, names)
    elif isinstance(node, str):
        out.append(node)


def answer_from(engine: str, data: dict) -> dict:
    """{text, names, sources[{url, domain, title}], shown} for any engine's response."""
    if engine in ("chatgpt", "gemini"):
        c = (data or {}).get("conversation") or {}
        text = c.get("answer") or ""
        srcs = [{"url": s.get("url") or "", "domain": domain_of(s.get("url") or "") or (s.get("domain") or ""),
                 "title": s.get("title") or ""} for s in c.get("sources") or []]
        return {"text": text, "names": markdown_names(text), "sources": srcs, "shown": bool(text)}
    block = data if engine == "aimode" else (data or {}).get("aiOverview") or {}
    out, names = [], []
    walk_text(block.get("textBlocks") or [], out, names)
    srcs = [{"url": r.get("link") or "", "domain": domain_of(r.get("link") or ""), "title": r.get("title") or ""}
            for r in block.get("references") or []]
    text = "\n".join(out)
    return {"text": text, "names": names, "sources": srcs, "shown": bool(text.strip())}


def markdown_names(text: str) -> list:
    names = re.findall(r"\*\*([^*\n]{2,60})\*\*", text)
    names += re.findall(r"^\s*\|\s*\**([^|*\n]{2,40}?)\**\s*\|", text, re.M)
    names += re.findall(r"^#{2,4}\s*(?:\d+[.)]\s*)?([^\n]{2,60})$", text, re.M)
    return names


def clean_name(raw: str) -> str | None:
    s = re.sub(r"[*_`#]", "", raw).strip()
    s = re.split(r"\s+[—–-]\s+|:|\(|\s+vs\.?\s+|,|/|Best for", s)[0].strip()
    s = re.sub(r"^\d+[.)]\s*", "", s).strip(" .")
    s = re.sub(r"\s+(\d+(\.\d+)?|GA4|360)$", "", s).strip()     # versions: "Google Analytics 4" -> "Google Analytics"
    words = s.split()
    if not (1 <= len(words) <= 4) or not (2 <= len(s) <= 40):
        return None
    if not (s[0].isupper() or s[0].isdigit()):
        return None
    if all(w.lower().strip(".:") in GENERIC for w in words) or s.lower() in GENERIC:
        return None
    if re.fullmatch(r"[A-Z]{1,4}\d+", s):          # "GA4": a short form of a name already counted
        return None
    if words[0].lower() in {"best", "top", "why", "how", "what", "which", "if", "for", "the", "our", "my", "a", "an",
                            "choose", "start", "use", "try", "pick", "consider", "go", "get", "anchor", "one"}:
        return None
    if any(w[0].isalpha() and w[0].islower() for w in words):    # "Monthly traffic volume" is a heading, not a product
        return None
    return s


def find(name: str, text: str) -> int:
    m = re.search(r"(?<![\w.])" + re.escape(name.lower()) + r"(?![\w])", text.lower())
    return m.start() if m else -1


# --------------------------------------------------------------------------- one run

def ask(client, cfg, prompt, sample):
    """Every engine's answer to one prompt, plus the Google results page it came with."""
    got, serp = {}, None
    for eng in cfg["engines"]:
        if eng == "chatgpt":
            data, err = client.get("chatgpt", {"prompt": prompt}, sample)
        elif eng == "gemini":
            data, err = client.get("gemini", {"prompt": prompt, "hl": cfg["hl_full"]}, sample)
        elif eng == "aimode":
            data, err = client.get("aimode", {"q": prompt, "gl": cfg["country"], "hl": cfg["language"]}, sample)
        else:
            data, err = client.get("serp", {"q": prompt, "gl": cfg["country"], "hl": cfg["language"]}, sample)
            serp = data
            ao = (data or {}).get("aiOverview") or {}
            if not err and ao.get("pageToken") and not ao.get("textBlocks"):
                extra, err2 = client.get("aioverview_fetch", {"pageToken": ao["pageToken"]}, sample)
                if not err2 and extra:
                    data = {"aiOverview": extra.get("aiOverview") or extra}
        got[eng] = {"error": err, **(answer_from(eng, data) if not err else {"text": "", "names": [], "sources": [], "shown": False})}
    return got, serp


def default_prompts(category: str) -> list:
    c = category.strip().rstrip("?")
    return [f"What is the best {c}?", f"What is the best {c} for a small business?", f"Which {c} do you recommend and why?"]


def analyse(brand, aliases, domain, results, competitors_given):
    """Names in every answer, the brand's place, who leads, which sources the engines lean on."""
    names_all = [aliases[0]] + [a for a in aliases[1:]]
    answers = [a for r in results for a in r["answers"].values() if a.get("shown")]
    # a competitor is a name an answer lists as an option (a list item, a bold lead, a table row), not one it
    # mentions in passing ("integrates with Google Ads"); it has to be listed in two answers to count
    listed = [{n for n in (clean_name(part) for raw in a["names"]
                           for part in re.split(r"\s+(?:or|and|&)\s+|\s*/\s*", raw)) if n} for a in answers]
    candidates = set().union(*listed) if listed else set()
    need = 2 if len(answers) >= 4 else 1
    pool = list(competitors_given) if competitors_given else [
        n for n in candidates if sum(1 for ls in listed if any(find(n, c) >= 0 for c in ls)) >= need]
    # merge names that are one inside the other ("Google Analytics" / "Google Analytics Free")
    pool = sorted(set(pool), key=len)
    merged = []
    for n in pool:
        if any(find(m, n) >= 0 for m in merged):
            continue
        merged.append(n)
    merged = [n for n in merged if not any(find(al, n) >= 0 or find(n, al) >= 0 for al in names_all)]
    for r in results:
        for eng, a in r["answers"].items():
            if not a.get("shown"):
                continue
            hits = []
            for n in [brand] + merged:
                keys = names_all if n == brand else [n]
                pos = min([p for p in (find(k, a["text"]) for k in keys) if p >= 0], default=-1)
                if pos >= 0:
                    hits.append((pos, n))
            order = [n for _, n in sorted(hits)]
            a["named"] = brand in order
            a["position"] = order.index(brand) + 1 if brand in order else None
            a["order"] = order
            a["own_site_cited"] = bool(domain) and any(domain in (s["domain"] or "") for s in a["sources"])
    board = {}
    for r in results:
        for eng, a in r["answers"].items():
            if not a.get("shown"):
                continue
            for i, n in enumerate(a["order"]):
                b = board.setdefault(n, {"answers": 0, "engines": set(), "positions": []})
                b["answers"] += 1
                b["engines"].add(eng)
                b["positions"].append(i + 1)
    # sources count once per answer: ChatGPT lists every page its search read, often the same one several times
    sources = {}
    for r in results:
        for eng, a in r["answers"].items():
            for d in dict.fromkeys(s["domain"] for s in a.get("sources") or [] if s["domain"]):
                e = sources.setdefault(d, {"count": 0, "engines": set(), "urls": []})
                e["count"] += 1
                e["engines"].add(eng)
            for s in a.get("sources") or []:
                e = sources.get(s["domain"])
                if e is not None and s["url"] and s["url"] not in e["urls"]:
                    e["urls"].append(s["url"])
    return board, sources


# --------------------------------------------------------------------------- rendering helpers

def pct(a, b):
    return f"{round(100 * a / b)}%" if b else "n/a"


def fmt_date(dt):
    return f"{dt:%b} {dt.day}, {dt.year}"


def demo_note(client):
    if not client.demo:
        return []
    meta = load_json(DEMO_DIR / "meta.json", {})
    return [f"> DEMO · real HasData answers recorded {meta.get('recorded_at', '')[:10]} for \"{meta.get('category', '')}\" · "
            "no key, no credits", ""]


def cost_line(client):
    if client.demo:
        return "demo data, 0 credits"
    return f"{client.calls} requests · {client.credits} credits" + (f", {client.cached} from today's cache" if client.cached else "")


# --------------------------------------------------------------------------- commands

def settings(args):
    country = (args.country or "us").lower()
    language = (args.language or "en").lower()
    engines = [e.strip() for e in (getattr(args, "engines", None) or ",".join(ENGINES)).split(",") if e.strip()]
    bad = [e for e in engines if e not in ENGINES]
    if bad:
        raise VisError(f"Unknown engine(s): {', '.join(bad)}. Choose from: {', '.join(ENGINES)}.")
    return {"country": country, "language": language, "hl_full": f"{language}-{country.upper()}", "engines": engines}


def cmd_check(args, client):
    cfg = settings(args)
    if client.demo and not args.brand:       # `check --demo` alone replays the recorded check
        meta = load_json(DEMO_DIR / "meta.json", {})
        args.brand, args.domain = meta.get("brand", ""), args.domain or meta.get("domain")
        args.category = args.category or meta.get("category")
    if not (args.brand or "").strip():
        raise VisError('Name the brand to check: check "Plausible" --category "website analytics tool".')
    brand = args.brand.strip()
    aliases = [brand] + [a.strip() for a in (args.alias or "").split(",") if a.strip()]
    if args.domain:
        aliases.append(args.domain.strip().lower())
    domain = (args.domain or "").strip().lower().replace("https://", "").replace("www.", "").strip("/")
    if args.prompts:
        prompts = [p.strip() for p in args.prompts.split("|") if p.strip()]
    elif args.category:
        prompts = default_prompts(args.category)
    else:
        raise VisError('Give a category (--category "website analytics tool") or your own questions (--prompts "q1|q2").')
    prompts = prompts[: args.max_prompts]
    competitors = [c.strip() for c in (args.competitors or "").split(",") if c.strip()]
    results, serps = [], []
    for p in prompts:
        for s in range(args.samples):
            answers, serp = ask(client, cfg, p, s)
            results.append({"prompt": p, "sample": s, "answers": answers})
            serps.append((p, serp))
    board, sources = analyse(brand, aliases, domain, results, competitors)
    google = []
    for p, serp in serps:
        if not serp or not domain:
            continue
        organic = serp.get("organicResults") or []
        pos = next((r.get("position") for r in organic if domain in domain_of(r.get("link") or "")), None)
        google.append((p, pos, len(organic)))
    run = {"brand": brand, "aliases": aliases, "domain": domain, "competitors": competitors, "category": args.category, "prompts": prompts, "samples": args.samples,
           "engines": cfg["engines"], "country": cfg["country"], "language": cfg["language"],
           "at": NOW.isoformat(timespec="seconds"), "results": results, "google": google}
    if not client.demo:
        save_json(HOME / "runs" / slug(brand) / f"{NOW:%Y%m%dT%H%M%S}.json", run)
    if args.json:
        return json.dumps({**run, "board": {k: {**v, "engines": sorted(v["engines"])} for k, v in board.items()},
                           "sources": {k: {**v, "engines": sorted(v["engines"])} for k, v in sources.items()}},
                          ensure_ascii=False, indent=1)
    return render_check(client, run, board, sources)


def render_check(client, run, board, sources):
    brand, engines = run["brand"], run["engines"]
    shown = [(r, e, a) for r in run["results"] for e, a in r["answers"].items() if a.get("shown")]
    named = [(r, e, a) for r, e, a in shown if a.get("named")]
    eng_named = {e for _, e, _ in named}
    eng_shown = {e for _, e, _ in shown}
    pos = [a["position"] for _, _, a in named]
    total_q = len(run["prompts"]) * run["samples"]
    out = demo_note(client) + [
        f"# AI visibility · {brand}" + (f" · \"{run['category']}\"" if run.get("category") else ""),
        f"{run['country'].upper()} · {run['language']} · {fmt_date(NOW)} · {len(run['prompts'])} question"
        f"{'s' if len(run['prompts']) > 1 else ''} × {len(engines)} engines"
        + (f" × {run['samples']} samples" if run["samples"] > 1 else "") + f" · {cost_line(client)}", ""]
    out.append(f"**Named by {len(eng_named)} of {len(eng_shown)} engines** · in {len(named)} of {len(shown)} answers"
               + (f" · average position {sum(pos) / len(pos):.1f}" if pos else ""))
    if run.get("google"):
        gp = [g[1] for g in run["google"] if g[1]]
        out.append(f"Google's classic results: {run['domain']} "
                   + (f"ranks #{min(gp)} at best" if gp else
                      f"is not on the first page ({max(g[-1] for g in run['google'])} results) for these questions"))
    out += ["", "| Engine | Named | Position | Your site in sources |", "|---|---|---|---|"]
    for e in engines:
        rows = [(r, a) for r in run["results"] for ee, a in r["answers"].items() if ee == e]
        sh = [a for _, a in rows if a.get("shown")]
        if not sh:
            errs = [a.get("error") for _, a in rows if a.get("error")]
            why = f"failed ({errs[0]})" if errs else "no answer shown for these questions"
            out.append(f"| {ENGINE_NAMES[e]} | {why} | | |")
            continue
        nm = [a for a in sh if a.get("named")]
        ps = ", ".join(f"#{a['position']}" if a.get("named") else "—" for a in sh)
        cited = "yes" if any(a.get("own_site_cited") for a in sh) else ("no" if run["domain"] else "—")
        out.append(f"| {ENGINE_NAMES[e]} | {len(nm)}/{len(sh)} | {ps} | {cited} |")
    out += ["", "## Who AI recommends", "", "| Brand | Engines | Answers | Average position |", "|---|---|---|---|"]
    ranked = sorted(board.items(), key=lambda kv: (-len(kv[1]["engines"]), -kv[1]["answers"], sum(kv[1]["positions"]) / len(kv[1]["positions"])))
    for n, b in ranked[:10]:
        mark = "**" if n == brand else ""
        out.append(f"| {mark}{n}{mark} | {len(b['engines'])}/{len(eng_shown)} | {b['answers']}/{len(shown)} | "
                   f"{sum(b['positions']) / len(b['positions']):.1f} |")
    if brand not in board:
        out.append(f"| **{brand}** | 0/{len(eng_shown)} | 0/{len(shown)} | — |")
    out += ["", "## Sources the engines cite", "", "| Source | Answers | Engines |", "|---|---|---|"]
    for d, s in sorted(sources.items(), key=lambda kv: (-len(kv[1]["engines"]), -kv[1]["count"]))[:8]:
        own = " (your site)" if run["domain"] and run["domain"] in d else ""
        out.append(f"| {d}{own} | {s['count']} | {', '.join(ENGINE_NAMES[e] for e in engines if e in s['engines'])} |")
    missing = [(r, e, a) for r, e, a in shown if not a.get("named")]
    out += ["", "## Where you are missing", ""]
    if not missing:
        out.append(f"Nowhere: every answer shown named {brand}.")
    for r, e, a in missing[:8]:
        lead = ", ".join(a["order"][:4]) or "no brand from the list"
        src = ", ".join(list(dict.fromkeys(x["domain"] for x in a["sources"] if x["domain"]))[:3]) or "no sources"
        out.append(f"- **{ENGINE_NAMES[e]}** · \"{r['prompt']}\" → names {lead}; cites {src}")
    out += ["", "---", "AI answers change from one run to the next. For steadier numbers use --samples 3. "
            "Next: `citations` checks which of the cited pages list your competitors but not you."]
    return "\n".join(out)


def cmd_prompts(args, client):
    cfg = settings(args)
    category = args.category.strip()
    serp, err = client.get("serp", {"q": category, "gl": cfg["country"], "hl": cfg["language"]})
    if err:
        raise VisError(f"Google search failed: {err}")
    trends, terr = client.get("trends", {"q": category, "geo": cfg["country"].upper(), "date": "today 12-m", "dataType": "relatedQueries"})
    paa = [q.get("question") for q in (serp or {}).get("relatedQuestions") or [] if q.get("question")]
    related = [r.get("query") for r in (serp or {}).get("relatedSearches") or [] if r.get("query")]
    rq = ((trends or {}).get("relatedQueries") or {}) if not terr else {}
    rising = [f"{r.get('query')} ({r.get('value')})" for r in rq.get("rising") or [] if r.get("query")]
    top = [r.get("query") for r in rq.get("top") or [] if r.get("query")]
    # questions a buyer asks while choosing; "best" and "alternatives" first, then "which", then "free"
    weights = [(r"\b(best|top|recommend\w*|alternatives?|vs\.?|versus)\b", 3), (r"\b(which|compare)\b", 2), (r"\bfree\b", 1)]
    stems = {w[:5] for w in re.findall(r"[a-z0-9]+", category.lower()) if len(w) > 2} or {category.lower()[:5]}
    seen, buyer = set(), []
    for q in paa + related + [r.split(" (")[0] for r in rising] + top:
        w = max([n for rx, n in weights if re.search(rx, q, re.I)] or [0])
        on_topic = sum(any(t.startswith(s) for t in re.findall(r"[a-z0-9]+", q.lower())) for s in stems) * 2 >= len(stems)
        if w and on_topic and q.lower() not in seen:
            seen.add(q.lower())
            buyer.append((-w, len(buyer), q))
    picks = [q for _, _, q in sorted(buyer)[:3]] or default_prompts(category)
    if args.json:
        return json.dumps({"people_also_ask": paa, "related_searches": related, "trends_rising": rising,
                           "trends_top": top, "suggested": picks}, ensure_ascii=False, indent=1)
    out = demo_note(client) + [f"# Buyer questions · \"{category}\"",
                               f"{cfg['country'].upper()} · {cfg['language']} · {fmt_date(NOW)} · {cost_line(client)}", ""]
    out += ["## People also ask (Google)", ""] + [f"- {q}" for q in paa] + [""] if paa else ["People also ask: none shown.", ""]
    out += ["## Related searches", ""] + [f"- {q}" for q in related[:8]] + [""] if related else []
    if rising:
        out += ["## Rising searches (Google Trends, 12 months)", ""] + [f"- {q}" for q in rising[:8]] + [""]
    elif top:
        out += ["## Top searches (Google Trends, 12 months)", ""] + [f"- {q}" for q in top[:8]] + [""]
    out += ["---", "Use them in a check:",
            f'`visibility.py check "<brand>" --prompts "{"|".join(picks[:3])}"`']
    return "\n".join(out)


def saved_runs(client, brand):
    if client.demo:
        return demo_runs(brand)
    return [r for r in (load_json(p, None) for p in sorted((HOME / "runs" / slug(brand)).glob("*.json"))) if r]


def cmd_citations(args, client):
    runs = saved_runs(client, args.brand)
    run = runs[-1] if runs else None
    if not run:
        raise VisError(f'No saved check for "{args.brand}". Run check first; citations reads its answers and costs '
                       "1 credit per page it opens.")
    brand, domain = run["brand"], run.get("domain") or ""
    analyse(brand, run.get("aliases") or [brand], domain, run["results"], run.get("competitors") or [])
    rivals = set()
    targets = {}
    for r in run["results"]:
        for e, a in r["answers"].items():
            if not a.get("shown") or a.get("named"):
                continue
            rivals.update(a.get("order") or [])
            for s in a.get("sources") or []:
                u = s.get("url") or ""
                if u.startswith("http") and (not domain or domain not in s.get("domain", "")):
                    t = targets.setdefault(u, {"title": s.get("title") or u, "engines": set(), "domain": s.get("domain")})
                    t["engines"].add(e)
    if not targets:
        return f"Every answer named {brand}, or the answers that did not cited no pages. Nothing to open."
    order = sorted(targets.items(), key=lambda kv: -len(kv[1]["engines"]))[: args.pages]
    rows = []
    for url, t in order:
        data, err = client.get("web", {"url": url}, body={"url": url, "outputFormat": ["text"], "jsRendering": False,
                                                           "proxyType": "datacenter"})
        text = ((data or {}).get("text") or (data or {}).get("content") or "") if not err else ""
        if err or not text:
            rows.append((url, t, None, [], err or "no text", None))
            continue
        has_brand = find(brand, text) >= 0 or (bool(domain) and domain in text.lower())
        listed = sorted(n for n in rivals if find(n, text) >= 0)
        # a competitor's own page (Google's page about Google Analytics) is not a page to get listed on
        own = next((n for n in rivals if find(n, t["title"]) >= 0 and n.split()[0].lower() in (t.get("domain") or "")), None)
        rows.append((url, t, has_brand, listed, None, own))
    if args.json:
        return json.dumps([{"url": u, "title": t["title"], "mentions_brand": h, "lists": l, "error": e, "competitor_own_page": o}
                           for u, t, h, l, e, o in rows], ensure_ascii=False, indent=1)
    out = demo_note(client) + [f"# Pages the engines cite where {brand} is missing",
                               f"From the check of {run['at'][:10]} · {cost_line(client)}", ""]
    third = [x for x in rows if not x[5] and x[2] is not None]
    gaps = [x for x in third if x[2] is False]
    if len(third) == 1:
        out.append(f"**The one third-party page opened {'leaves ' + brand + ' out' if gaps else 'already mentions ' + brand}.**")
    else:
        out.append(f"**{len(gaps)} of {len(third)} third-party pages opened leave {brand} out.**")
    if gaps:
        out.append("Getting onto these pages is the most direct way into the answers that cite them.")
    if not rivals:
        out.append("No competitor names were found in those answers; run the check with --competitors to name them.")
    out.append("")
    for u, t, h, l, e, o in sorted(rows, key=lambda x: (bool(x[5]), x[2] is not False)):
        title = re.sub(r"\s+", " ", t["title"])[:90]
        if o:
            out.append(f"- [{title}]({u}) · {o}'s own page")
        elif e:
            out.append(f"- [{title}]({u}) · could not open ({e[:60]})")
        elif h:
            out.append(f"- [{title}]({u}) · already mentions {brand}")
        else:
            out.append(f"- [{title}]({u}) · lists {', '.join(l[:8]) or 'none of the competitors'}"
                       f" · not {brand} · cited by {', '.join(ENGINE_NAMES[x] for x in sorted(t['engines']))}")
    return "\n".join(out)


def cmd_history(args, client):
    runs = saved_runs(client, args.brand)
    if not runs:
        raise VisError(f'No saved checks for "{args.brand}" yet. Every check is saved; run one first.')
    rows = []
    for run in runs:
        # read every saved answer again with today's rules, so two runs are always compared the same way
        analyse(run["brand"], run.get("aliases") or [run["brand"]], run.get("domain") or "", run["results"], run.get("competitors") or [])
        shown = [a for r in run["results"] for a in r["answers"].values() if a.get("shown")]
        named = [a for a in shown if a.get("named")]
        engines = {e for r in run["results"] for e, a in r["answers"].items() if a.get("named")}
        pos = [a["position"] for a in named if a.get("position")]
        rows.append((run["at"][:16].replace("T", " "), len(engines), len({e for r in run["results"] for e, a in r["answers"].items() if a.get("shown")}),
                     len(named), len(shown), (sum(pos) / len(pos)) if pos else None, run))
    out = demo_note(client) + [f"# AI visibility over time · {runs[-1]['brand']}", "",
                               "| Run | Engines naming you | Answers naming you | Average position |", "|---|---|---|---|"]
    for at, en, es, an, ans, p, _ in rows:
        out.append(f"| {at} | {en}/{es} | {an}/{ans} | {p:.1f} |" if p else f"| {at} | {en}/{es} | {an}/{ans} | — |")
    if len(rows) >= 2:
        a, b = rows[-2][6], rows[-1][6]
        def leaders(run):
            s = set()
            for r in run["results"]:
                for x in r["answers"].values():
                    s.update((x.get("order") or [])[:3])
            return s
        new, gone = sorted(leaders(b) - leaders(a)), sorted(leaders(a) - leaders(b))
        out.append("")
        if new:
            out.append("New in the top three of some answer since the run before: " + ", ".join(new))
        if gone:
            out.append("Dropped out of the top three since the run before: " + ", ".join(gone))
    else:
        out += ["", "One run so far. Run check again later with the same questions to see what moved."]
    return "\n".join(out)


# --------------------------------------------------------------------------- main

def build_parser():
    p = argparse.ArgumentParser(prog="visibility.py", description="AI visibility on HasData APIs.")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--demo", action="store_true", help="recorded answers, no key, no credits")
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--country", help="two-letter code, default us")
        sp.add_argument("--language", help="two-letter code, default en")
        return sp

    s = common(sub.add_parser("check", help="does AI name your brand, and who instead"))
    s.add_argument("brand", nargs="?", help="the brand to look for (with --demo, optional)")
    s.add_argument("--category", help='what buyers look for, e.g. "website analytics tool"')
    s.add_argument("--prompts", help='your own questions, separated by "|"')
    s.add_argument("--domain", help="your site, e.g. plausible.io: counts citations and Google rank")
    s.add_argument("--alias", help="other spellings of the brand, comma-separated")
    s.add_argument("--competitors", help="track these names instead of finding them in the answers")
    s.add_argument("--engines", help=f"comma list of: {', '.join(ENGINES)}")
    s.add_argument("--samples", type=int, default=1, help="ask each question this many times (answers vary)")
    s.add_argument("--max-prompts", type=int, default=5)

    s = common(sub.add_parser("prompts", help="buyer questions from Google for a category"))
    s.add_argument("category")

    s = common(sub.add_parser("citations", help="cited pages that list competitors but not you"))
    s.add_argument("brand")
    s.add_argument("--pages", type=int, default=5, help="how many cited pages to open (1 credit each)")

    s = common(sub.add_parser("history", help="how the brand's visibility moved between checks"))
    s.add_argument("brand")
    return p


def main(argv=None) -> int:
    global NOW
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    client = Client(demo=args.demo)
    if args.demo:
        meta = load_json(DEMO_DIR / "meta.json", {})
        try:
            NOW = datetime.fromisoformat(meta.get("recorded_at", "").replace("Z", "+00:00")) or NOW
        except ValueError:
            pass
    try:
        if args.cmd in ("check", "prompts") and not args.demo:
            client.need_key()
        result = {"check": cmd_check, "prompts": cmd_prompts, "citations": cmd_citations, "history": cmd_history}[args.cmd](args, client)
    except VisError as e:
        print(f"ai-visibility: {e}", file=sys.stderr)
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
