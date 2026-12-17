"""Build skills/ai-visibility/demo/ from a real recording.

1. Run the commands live with AI_VISIBILITY_HOME pointing at an empty folder, e.g.
       AI_VISIBILITY_HOME=/tmp/rec python skills/ai-visibility/scripts/visibility.py check "Brand" \
           --category "the category" --domain brand.com
       AI_VISIBILITY_HOME=/tmp/rec python skills/ai-visibility/scripts/visibility.py citations "Brand"
       AI_VISIBILITY_HOME=/tmp/rec python skills/ai-visibility/scripts/visibility.py prompts "the category"
   Every response lands in /tmp/rec/cache/<date>/.
2. python tools/make_demo.py /tmp/rec --brand "Brand" --category "the category" --domain brand.com

Only the fields the engine reads are kept. Pages opened by `citations` keep short excerpts around the brand
names the engine looks for, never the whole page. The demo check is then re-run on the trimmed responses and
saved as the demo's run, so `citations --demo` and `history --demo` read exactly what `check --demo` prints.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "skills" / "ai-visibility" / "scripts"
DEMO = ROOT / "skills" / "ai-visibility" / "demo"
sys.path.insert(0, str(ENGINE))
import visibility as vis  # noqa: E402


def pick(d, keys):
    return {k: d[k] for k in keys if k in d and d[k] is not None}


def trim(kind: str, data: dict) -> dict:
    if kind in ("chatgpt", "gemini"):
        c = data.get("conversation") or {}
        return {"conversation": dict(pick(c, ["answer", "model", "usedWebSearch"]),
                                     sources=[pick(s, ["title", "url", "domain"]) for s in c.get("sources") or []])}
    if kind == "aimode":
        return {"textBlocks": data.get("textBlocks") or [],
                "references": [pick(r, ["index", "title", "link", "source"]) for r in data.get("references") or []]}
    if kind == "aioverview_fetch":
        ao = data.get("aiOverview") or data
        return {"aiOverview": {"textBlocks": ao.get("textBlocks") or [],
                               "references": [pick(r, ["index", "title", "link", "source"]) for r in ao.get("references") or []]}}
    if kind == "serp":
        ao = data.get("aiOverview") or {}
        keep = {"organicResults": [pick(r, ["position", "title", "link"]) for r in data.get("organicResults") or []],
                "relatedQuestions": [pick(r, ["question"]) for r in data.get("relatedQuestions") or []],
                "relatedSearches": [pick(r, ["query"]) for r in data.get("relatedSearches") or []]}
        if ao:
            keep["aiOverview"] = (pick(ao, ["pageToken"]) if ao.get("pageToken") and not ao.get("textBlocks") else
                                  {"textBlocks": ao.get("textBlocks") or [],
                                   "references": [pick(r, ["index", "title", "link", "source"]) for r in ao.get("references") or []]})
        return keep
    if kind == "trends":
        return {"relatedQueries": data.get("relatedQueries") or {}}
    if kind == "web":
        return {"text": data.get("text") or data.get("content") or ""}
    raise ValueError(kind)


def excerpts(text: str, names, width: int = 90) -> str:
    """Short windows of a page around each name the engine looks for; the rest of the page is dropped."""
    spans = []
    for n in names:
        for m in re.finditer(r"(?<![\w.])" + re.escape(n.lower()) + r"(?![\w])", text.lower()):
            spans.append((max(0, m.start() - width), min(len(text), m.end() + width)))
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return " … ".join(re.sub(r"\s+", " ", text[a:b]).strip() for a, b in merged[:40])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("home", help="the AI_VISIBILITY_HOME used for the recording")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--category", required=True)
    ap.add_argument("--domain", default="")
    ap.add_argument("--day", help="cache day to use, default the last one")
    args = ap.parse_args()
    home = Path(args.home)
    day = home / "cache" / args.day if args.day else sorted((home / "cache").iterdir())[-1]
    (DEMO / "responses").mkdir(parents=True, exist_ok=True)
    (DEMO / "runs").mkdir(parents=True, exist_ok=True)
    for old in list((DEMO / "responses").glob("*.json")) + list((DEMO / "runs").glob("*.json")):
        old.unlink()
    pages = {}
    for f in sorted(day.glob("*.json")):
        kind = f.name[:-5].rsplit("-", 1)[0]
        data = trim(kind, json.loads(f.read_text(encoding="utf-8")))
        if kind == "web":
            pages[f.name] = data
            continue
        (DEMO / "responses" / f.name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    recorded = max(f.stat().st_mtime for f in day.glob("*.json"))
    at = datetime.fromtimestamp(recorded, timezone.utc).replace(microsecond=0)
    meta = {"recorded_at": at.isoformat(), "brand": args.brand, "category": args.category, "domain": args.domain,
            "country": "us", "language": "en",
            "note": "Real HasData API responses, trimmed to the fields the engine reads; cited pages kept as excerpts."}
    (DEMO / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    # the demo check, re-run on the trimmed answers, becomes the demo's saved run
    vis.NOW = at
    argv = ["check", args.brand, "--category", args.category, "--demo", "--json"] + (["--domain", args.domain] if args.domain else [])
    a = vis.build_parser().parse_args(argv)
    run = json.loads(vis.cmd_check(a, vis.Client(demo=True)))
    names = {args.brand, args.domain} | set(run["board"]) - {""}
    for key in ("board", "sources"):
        run.pop(key)
    (DEMO / "runs" / f"{at:%Y%m%dT%H%M%S}.json").write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, data in pages.items():
        data["text"] = excerpts(data["text"], [n for n in names if n])
        (DEMO / "responses" / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    size = sum(f.stat().st_size for f in DEMO.rglob("*.json"))
    print(f"demo: {len(list((DEMO / 'responses').glob('*.json')))} responses from {day.name}, {size // 1024} KB")


if __name__ == "__main__":
    main()
