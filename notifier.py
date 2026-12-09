#!/usr/bin/env python3
"""Google Maps ゲームセンターの新着レビューを SerpApi で取得し Discord に通知する。"""
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
STORES_FILE = ROOT / "stores.json"
STATE_FILE = ROOT / "state.json"
SERP = "https://serpapi.com/search.json"
MAX_SEEN = 300  # 店舗ごとに保持する既読ID数


def http_json(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "gc-review-notifier"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    return json.loads(body) if body else {}


def serp(params):
    params["api_key"] = os.environ["SERPAPI_KEY"]
    return http_json(SERP + "?" + urllib.parse.urlencode(params))


def fetch_reviews(data_id):
    res = serp({"engine": "google_maps_reviews", "data_id": data_id, "sort_by": "newestFirst", "hl": "ja"})
    if "error" in res:
        raise RuntimeError(res["error"])
    return res.get("reviews", [])


def notify(webhook, store, r):
    rating = int(r.get("rating") or 0)
    user = (r.get("user") or {}).get("name", "匿名")
    text = r.get("snippet") or r.get("extracted_snippet", {}).get("original") or "(本文なし)"
    embed = {
        "title": f"{store['name']}",
        "url": r.get("link") or None,
        "description": text[:1800],
        "color": 0x2ECC71 if rating >= 4 else 0xF1C40F if rating == 3 else 0xE74C3C,
        "fields": [{"name": "評価", "value": "★" * rating + "☆" * (5 - rating), "inline": True},
                   {"name": "投稿者", "value": user, "inline": True}],
        "footer": {"text": r.get("date", "")},
    }
    http_json(webhook, json.dumps({"embeds": [embed]}).encode())


def find(query):
    res = serp({"engine": "google_maps", "type": "search", "q": query, "hl": "ja"})
    for p in res.get("local_results", [])[:5]:
        print(f'{p.get("title")} | {p.get("address")}\n  "data_id": "{p.get("data_id")}"')


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--find":
        return find(" ".join(sys.argv[2:]))

    webhook = os.environ["DISCORD_WEBHOOK_URL"]
    stores = json.loads(STORES_FILE.read_text(encoding="utf-8"))
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    errors = 0

    for s in stores:
        try:
            reviews = fetch_reviews(s["data_id"])
        except Exception as e:
            print(f"[ERROR] {s['name']}: {e}", file=sys.stderr)
            errors += 1
            continue
        seen = state.get(s["data_id"])
        ids = [r["review_id"] for r in reviews if r.get("review_id")]
        if seen is None:  # 初回は通知せず既読登録のみ(大量通知防止)
            state[s["data_id"]] = ids[:MAX_SEEN]
            print(f"[INIT] {s['name']}: {len(ids)}件を既読登録")
            continue
        new = [r for r in reviews if r.get("review_id") and r["review_id"] not in seen]
        for r in reversed(new):  # 古い順に通知
            notify(webhook, s, r)
        state[s["data_id"]] = (ids + seen)[:MAX_SEEN] if new else seen
        print(f"[OK] {s['name']}: 新着{len(new)}件")

    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    sys.exit(1 if errors == len(stores) else 0)


if __name__ == "__main__":
    main()
