"""
Twitter Keyword Monitor → Telegram Alerter
=========================================
Platform  : Railway (24/7)
API       : TwitterAPI.io
Interval  : Every 5 minutes
"""

import os
import json
import time
import logging
import csv
import requests
from datetime import datetime
from pathlib import Path

# ─────────────────────────────────────────
#  CONFIG — Set these in Railway Variables
# ─────────────────────────────────────────
TWITTER_API_KEY   = os.getenv("TWITTER_API_KEY",   "YOUR_TWITTERAPI_IO_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID",   "YOUR_TELEGRAM_CHAT_ID")

POLL_INTERVAL_SEC  = 5 * 60          # 5 minutes
MAX_RESULTS_PER_KW = 10              # tweets per keyword per poll
TWEET_TEXT_LIMIT   = 200             # characters shown in alert

# ─────────────────────────────────────────
#  PATHS  (Railway Volume → /data)
# ─────────────────────────────────────────
DATA_DIR       = Path(os.getenv("DATA_DIR", "/data"))
SEEN_IDS_FILE  = DATA_DIR / "seen_ids.json"
KEYWORDS_FILE  = Path("keywords.txt")   # also checks keywords.csv

# ─────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)


# ══════════════════════════════════════════
#  KEYWORDS LOADER
# ══════════════════════════════════════════
def load_keywords() -> list[str]:
    """Load keywords from keywords.txt or keywords.csv"""
    keywords = []

    # Try .txt first
    if Path("keywords.txt").exists():
        with open("keywords.txt", "r", encoding="utf-8") as f:
            for line in f:
                kw = line.strip()
                if kw and not kw.startswith("#"):
                    keywords.append(kw)
        log.info(f"✅ Loaded {len(keywords)} keywords from keywords.txt")
        return keywords

    # Try .csv next
    if Path("keywords.csv").exists():
        with open("keywords.csv", "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                if row:
                    kw = row[0].strip()
                    if kw and not kw.startswith("#"):
                        keywords.append(kw)
        log.info(f"✅ Loaded {len(keywords)} keywords from keywords.csv")
        return keywords

    log.warning("⚠️  No keywords.txt or keywords.csv found!")
    return []


# ══════════════════════════════════════════
#  SEEN IDs (Duplicate Prevention)
# ══════════════════════════════════════════
def load_seen_ids() -> set:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if SEEN_IDS_FILE.exists():
        try:
            with open(SEEN_IDS_FILE, "r") as f:
                data = json.load(f)
                return set(data.get("ids", []))
        except Exception as e:
            log.error(f"Error loading seen_ids: {e}")
    return set()


def save_seen_ids(seen_ids: set):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Keep only last 50,000 IDs to prevent file bloat
    ids_list = list(seen_ids)[-50000:]
    with open(SEEN_IDS_FILE, "w") as f:
        json.dump({"ids": ids_list, "updated": datetime.utcnow().isoformat()}, f)


# ══════════════════════════════════════════
#  TWITTER API
# ══════════════════════════════════════════
def search_tweets(keyword: str) -> list[dict]:
    """
    Search tweets via TwitterAPI.io
    Docs: https://twitterapi.io/docs
    """
    url = "https://api.twitterapi.io/twitter/tweet/advanced_search"
    headers = {
        "X-API-Key": TWITTER_API_KEY,
        "Content-Type": "application/json"
    }
    params = {
        "query": keyword,
        "queryType": "Latest",   # Latest tweets first
        "count": MAX_RESULTS_PER_KW
    }

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        # TwitterAPI.io returns tweets in data.tweets or data.data
        tweets = data.get("tweets", data.get("data", []))
        log.info(f"🔍 '{keyword}' → {len(tweets)} tweets fetched")
        return tweets

    except requests.exceptions.HTTPError as e:
        log.error(f"HTTP Error for '{keyword}': {e} | Response: {resp.text[:200]}")
    except requests.exceptions.ConnectionError:
        log.error(f"Connection error for '{keyword}' — check internet/API")
    except requests.exceptions.Timeout:
        log.error(f"Timeout for '{keyword}'")
    except Exception as e:
        log.error(f"Unexpected error for '{keyword}': {e}")

    return []


# ══════════════════════════════════════════
#  TELEGRAM ALERT
# ══════════════════════════════════════════
def send_telegram_alert(tweet: dict, keyword: str):
    """Send formatted Telegram alert for a new tweet"""

    # Extract fields — TwitterAPI.io field names
    tweet_id   = str(tweet.get("id") or tweet.get("id_str", ""))
    username   = tweet.get("author", {}).get("userName") \
                 or tweet.get("user", {}).get("screen_name", "unknown")
    full_text  = tweet.get("text") or tweet.get("full_text", "")
    created_at = tweet.get("createdAt") or tweet.get("created_at", "")

    # Truncate text
    short_text = full_text[:TWEET_TEXT_LIMIT]
    if len(full_text) > TWEET_TEXT_LIMIT:
        short_text += "..."

    # Build tweet URL
    tweet_url = f"https://twitter.com/{username}/status/{tweet_id}"

    # Format timestamp
    try:
        dt = datetime.strptime(created_at[:19], "%Y-%m-%dT%H:%M:%S")
        time_str = dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        time_str = created_at[:19] if created_at else "N/A"

    # Build message (Telegram MarkdownV2 escaped)
    message = (
        f"🔔 *New Tweet Found\\!*\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 *User:* @{escape_md(username)}\n"
        f"🔑 *Keyword:* `{escape_md(keyword)}`\n"
        f"📝 *Tweet:*\n{escape_md(short_text)}\n\n"
        f"🔗 [View Tweet]({tweet_url})\n"
        f"⏰ {escape_md(time_str)}"
    )

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "MarkdownV2",
        "disable_web_page_preview": False
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        log.info(f"📨 Alert sent → @{username} [{keyword}]")
        return True
    except requests.exceptions.HTTPError as e:
        log.error(f"Telegram HTTP Error: {e} | {resp.text[:200]}")
    except Exception as e:
        log.error(f"Telegram error: {e}")
    return False


def escape_md(text: str) -> str:
    """Escape special chars for Telegram MarkdownV2"""
    special = r"\_*[]()~`>#+-=|{}.!"
    for ch in special:
        text = text.replace(ch, f"\\{ch}")
    return text


# ══════════════════════════════════════════
#  STARTUP TEST
# ══════════════════════════════════════════
def send_startup_message():
    keywords = load_keywords()
    msg = (
        f"🚀 *Twitter Monitor Started\\!*\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📋 Keywords loaded: *{len(keywords)}*\n"
        f"⏱ Poll interval: *Every 5 minutes*\n"
        f"💾 Seen IDs: *{len(load_seen_ids())}*\n\n"
        f"✅ Bot is now monitoring tweets\\!"
    )
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": msg,
            "parse_mode": "MarkdownV2"
        }, timeout=10)
        resp.raise_for_status()
        log.info("✅ Startup message sent to Telegram")
    except Exception as e:
        log.error(f"Startup message failed: {e}")


# ══════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════
def run():
    log.info("=" * 50)
    log.info("  Twitter Keyword Monitor — Starting Up")
    log.info("=" * 50)

    # Validate config
    if "YOUR_" in TWITTER_API_KEY:
        log.error("❌ TWITTER_API_KEY not set in environment variables!")
        return
    if "YOUR_" in TELEGRAM_BOT_TOKEN:
        log.error("❌ TELEGRAM_BOT_TOKEN not set in environment variables!")
        return
    if "YOUR_" in TELEGRAM_CHAT_ID:
        log.error("❌ TELEGRAM_CHAT_ID not set in environment variables!")
        return

    send_startup_message()

    while True:
        cycle_start = time.time()
        keywords = load_keywords()

        if not keywords:
            log.warning("No keywords found. Waiting 60s...")
            time.sleep(60)
            continue

        seen_ids = load_seen_ids()
        new_count = 0

        for keyword in keywords:
            tweets = search_tweets(keyword)

            for tweet in tweets:
                tweet_id = str(tweet.get("id") or tweet.get("id_str", ""))
                if not tweet_id:
                    continue

                if tweet_id in seen_ids:
                    continue  # Already alerted

                # New tweet found!
                success = send_telegram_alert(tweet, keyword)
                if success:
                    seen_ids.add(tweet_id)
                    new_count += 1
                    time.sleep(0.5)  # Avoid Telegram flood limit

            time.sleep(1)  # Small delay between keyword searches

        save_seen_ids(seen_ids)

        elapsed = time.time() - cycle_start
        log.info(f"✅ Cycle done — {new_count} new alerts | {elapsed:.1f}s elapsed")

        # Sleep for remaining interval
        sleep_time = max(0, POLL_INTERVAL_SEC - elapsed)
        log.info(f"💤 Sleeping {sleep_time:.0f}s until next cycle...")
        time.sleep(sleep_time)


if __name__ == "__main__":
    run()
