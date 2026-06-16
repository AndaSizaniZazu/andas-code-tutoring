"""
Anda's Code Tutoring - Reddit Lead Finder
==========================================
Uses DuckDuckGo to search Reddit for struggling students.
No API key, no login, no registration needed.

Setup (one time):
    pip install duckduckgo-search

Usage:
    python find_leads.py
    python find_leads.py --topic react
    python find_leads.py --topic csharp --limit 20
    python find_leads.py --save
"""

import time
import argparse
import csv
import os
import sys
from datetime import datetime

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    from ddgs import DDGS
except ImportError:
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        print("\n  Run this first:  pip install ddgs\n")
        sys.exit(1)

# ── CONFIG ────────────────────────────────────────────────────────────────────

TOPICS = {
    "all": [
        "site:reddit.com struggling with coding help",
        "site:reddit.com confused programming beginner help",
        "site:reddit.com stuck on my code please help",
        "site:reddit.com don't understand programming",
        "site:reddit.com need help learning to code",
    ],
    "csharp": [
        'site:reddit.com "struggling with C#"',
        'site:reddit.com "C#" confused beginner help',
        'site:reddit.com "C#" stuck "don\'t understand"',
        'site:reddit.com "entity framework" help stuck',
        'site:reddit.com "ASP.NET MVC" struggling help',
        'site:reddit.com "async await" confused C#',
    ],
    "mvc": [
        'site:reddit.com "ASP.NET MVC" struggling help',
        'site:reddit.com "ASP.NET MVC" confused beginner',
        'site:reddit.com "razor views" help stuck',
        'site:reddit.com "entity framework core" confused',
    ],
    "blazor": [
        'site:reddit.com "Blazor" struggling help',
        'site:reddit.com "Blazor" confused beginner',
        'site:reddit.com "Blazor" stuck help',
    ],
    "react": [
        'site:reddit.com "struggling with React"',
        'site:reddit.com "React hooks" confused help',
        'site:reddit.com "useState" "useEffect" stuck',
        'site:reddit.com "React" beginner help confused',
        'site:reddit.com "React props" confused help',
    ],
    "python": [
        'site:reddit.com "struggling with Python"',
        'site:reddit.com "Python" confused beginner help',
        'site:reddit.com "Python" stuck "don\'t understand"',
        'site:reddit.com "Python" classes functions confused',
    ],
    "langchain": [
        'site:reddit.com "LangChain" confused help',
        'site:reddit.com "LangChain" stuck beginner',
        'site:reddit.com "RAG pipeline" help confused',
        'site:reddit.com "langchain" struggling',
    ],
}

DISTRESS_WORDS = [
    "struggling", "stuck", "confused", "help", "don't understand",
    "lost", "failing", "can't figure", "no idea", "beginner",
    "frustrating", "desperate", "please help", "can someone",
    "explain", "assignment", "homework", "deadline", "newbie",
]

REPLY_TEMPLATES = {
    "csharp":    "Happy to help! I do 1-on-1 C#/.NET tutoring online at $20/hr. Feel free to DM.",
    "mvc":       "ASP.NET MVC trips a lot of people up at first. I tutor it 1-on-1 at $20/hr - DM me.",
    "blazor":    "Blazor has some quirks but clicks fast once you see the pattern. I tutor Blazor 1-on-1 at $20/hr - DM if you want a session.",
    "react":     "React's mental model is the tricky part. I do 1-on-1 React tutoring at $20/hr - DM me if you'd like to work through it.",
    "python":    "Happy to walk through this with you. I do 1-on-1 Python tutoring at $20/hr. DM anytime.",
    "langchain": "LangChain is dense at first but very learnable. I tutor LangChain/AI dev 1-on-1 at $20/hr - DM me.",
    "all":       "Happy to help! I do 1-on-1 coding tutoring (C#, React, Python, MVC, Blazor, LangChain) at $20/hr. DM if you'd like a session.",
}

# ── SCORING ───────────────────────────────────────────────────────────────────

def score_result(r):
    title = (r.get("title") or "").lower()
    body  = (r.get("body")  or "").lower()
    full  = title + " " + body
    score = 0

    for word in DISTRESS_WORDS:
        if word in full:  score += 2
        if word in title: score += 3

    if "?" in (r.get("title") or ""):
        score += 2

    # Prefer direct question posts (reddit URLs with /comments/)
    if "/comments/" in (r.get("href") or ""):
        score += 4

    # Penalise tutorial/blog results that aren't actual posts
    url = (r.get("href") or "").lower()
    if any(x in url for x in ["medium.com", "stackoverflow.com", "github.com", "youtube.com"]):
        score -= 5

    return score

# ── DISPLAY ───────────────────────────────────────────────────────────────────

def print_result(r, rank):
    title   = r.get("title", "No title")
    url     = r.get("href",  "")
    snippet = (r.get("body") or "").strip()[:200].replace("\n", " ")
    rel     = r.get("_rel", 0)
    bar     = "#" * min(rel, 10)

    print(f"\n{'-'*64}")
    print(f"  #{rank}  Relevance: {bar} ({rel})")
    print(f"  {title}")
    if snippet:
        print(f'  "{snippet}..."')
    print(f"  -> {url}")

# ── MAIN ──────────────────────────────────────────────────────────────────────

def run(topic="all", limit=15, save=False):
    queries = TOPICS.get(topic, TOPICS["all"])
    seen    = set()
    results = []

    print(f"\n{'='*64}")
    print(f"  Anda's Code Tutoring - Reddit Lead Finder")
    print(f"  Topic: {topic.upper()}  |  Max results: {limit}")
    print(f"  Engine: DuckDuckGo (no login needed)")
    print(f"{'='*64}")

    ddgs = DDGS()

    for i, query in enumerate(queries, 1):
        print(f"\n  [{i}/{len(queries)}] Searching: {query}")
        try:
            hits = list(ddgs.text(query, max_results=10, timelimit="w"))
            new = 0
            for r in hits:
                url = r.get("href", "")
                if url in seen:
                    continue
                # Only keep Reddit posts
                if "reddit.com" not in url:
                    continue
                rel = score_result(r)
                if rel < 0:
                    continue
                r["_rel"] = rel
                seen.add(url)
                results.append(r)
                new += 1
            print(f"     Found {new} new relevant posts")
        except Exception as e:
            print(f"     [!] Search failed: {e}")
        time.sleep(2)

    results.sort(key=lambda r: r["_rel"], reverse=True)
    results = results[:limit]

    if not results:
        print("\n  No posts found. Try --topic all or run again in a few minutes.")
        return

    print(f"\n\n{'='*64}")
    print(f"  TOP {len(results)} POSTS TO REPLY TO")
    print(f"{'='*64}")

    for rank, r in enumerate(results, 1):
        print_result(r, rank)

    template = REPLY_TEMPLATES.get(topic, REPLY_TEMPLATES["all"])

    print(f"\n\n{'='*64}")
    print(f"  REPLY TEMPLATE  (always adapt before posting!)")
    print(f"{'='*64}")
    print(f'\n  "{template}"\n')
    print("  Golden rules:")
    print("  [+] Answer their question first - be genuinely helpful")
    print("  [+] Mention tutoring once, at the end, naturally")
    print("  [+] Max 3-4 posts per day so it never looks spammy")
    print("  [+] Personalise each reply to their specific problem")
    print()
    print("  WhatsApp : 068 239 9185")
    print("  Site     : https://andasizanizazu.github.io/andas-code-tutoring/")
    print("  Lead page: https://andasizanizazu.github.io/andas-code-tutoring/leads.html")
    print()

    if save:
        fname = f"leads_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.csv"
        fpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), fname)
        with open(fpath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["rank","title","url","relevance","snippet"])
            writer.writeheader()
            for rank, r in enumerate(results, 1):
                writer.writerow({
                    "rank":      rank,
                    "title":     r.get("title", ""),
                    "url":       r.get("href", ""),
                    "relevance": r.get("_rel", 0),
                    "snippet":   (r.get("body") or "")[:300],
                })
        print(f"  Saved -> {fpath}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find Reddit posts to reply to for tutoring leads")
    parser.add_argument("--topic", default="all", choices=list(TOPICS.keys()))
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    run(topic=args.topic, limit=args.limit, save=args.save)
