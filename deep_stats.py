#!/usr/bin/env python3
"""Extract deep personal stats from conversations.json for the dashboard."""
import json, datetime, os, sys
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding='utf-8')

with open(r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\conversations.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# --- Monthly data ---
monthly = defaultdict(int)
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct)
        monthly[d.strftime("%Y-%m")] += 1

print("=== MONTHLY ===")
for k in sorted(monthly.keys()):
    print(f"  {k}: {monthly[k]}")

# --- Hourly distribution ---
hourly = defaultdict(int)
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct)
        hourly[d.hour] += 1
print("=== HOURLY ===")
for h in range(24):
    print(f"  {h:02d}h: {hourly[h]}")

# --- Weekday distribution ---
weekday = defaultdict(int)
wdnames = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct)
        weekday[d.weekday()] += 1
print("=== WEEKDAY ===")
for i in range(7):
    print(f"  {wdnames[i]}: {weekday[i]}")

# --- Avg messages per conversation ---
msg_counts = []
for c in data:
    mapping = c.get("mapping", {})
    count = 0
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role", "") in ("user", "assistant"):
            count += 1
    msg_counts.append(count)
avg_msgs = sum(msg_counts) / len(msg_counts) if msg_counts else 0
max_msgs = max(msg_counts)
max_idx = msg_counts.index(max_msgs)
longest_title = data[max_idx].get("title", "?")
print(f"=== AVG MSGS PER CONV: {avg_msgs:.1f} ===")
print(f"=== MAX MSGS: {max_msgs} in: {longest_title} ===")

# --- Most used GPT models ---
models = Counter()
for c in data:
    mapping = c.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg:
            md = msg.get("metadata", {})
            m = md.get("model_slug", "")
            if m:
                models[m] += 1
print("=== MODELS ===")
for m, cnt in models.most_common(10):
    print(f"  {m}: {cnt}")

# --- Languages ---
german_titles = 0
english_titles = 0
for c in data:
    t = (c.get("title", "") or "").lower()
    de_words = ["und", "fuer", "der", "die", "das", "ein", "eine", "mit", "ist", "auf", "von", "wie", "ich", "nicht", "nach"]
    en_words = ["the", "and", "for", "how", "with", "this", "from", "what", "using", "create", "help", "make", "write"]
    de_score = sum(1 for w in de_words if (" " + w + " ") in (" " + t + " "))
    en_score = sum(1 for w in en_words if (" " + w + " ") in (" " + t + " "))
    if de_score > en_score:
        german_titles += 1
    elif en_score > de_score:
        english_titles += 1
mixed_count = len(data) - german_titles - english_titles
print(f"=== LANGUAGE: DE={german_titles}, EN={english_titles}, ambiguous={mixed_count} ===")

# --- Top 5 longest conversations ---
conv_sizes = []
for c in data:
    mapping = c.get("mapping", {})
    total_chars = 0
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role", "") in ("user", "assistant"):
            content = msg.get("content", {})
            parts = content.get("parts", [])
            for p in parts:
                if isinstance(p, str):
                    total_chars += len(p)
    conv_sizes.append((total_chars, c.get("title", "?")))
conv_sizes.sort(reverse=True)
print("=== TOP 5 LONGEST CONVERSATIONS ===")
for chars, title in conv_sizes[:5]:
    print(f"  {chars:>8} chars: {title[:70]}")

# --- Daily streak ---
daily = set()
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct).strftime("%Y-%m-%d")
        daily.add(d)

sorted_days = sorted(daily)
max_streak = 1
current_streak = 1
for i in range(1, len(sorted_days)):
    d1 = datetime.datetime.strptime(sorted_days[i - 1], "%Y-%m-%d")
    d2 = datetime.datetime.strptime(sorted_days[i], "%Y-%m-%d")
    if (d2 - d1).days == 1:
        current_streak += 1
        max_streak = max(max_streak, current_streak)
    else:
        current_streak = 1
print(f"=== MAX STREAK: {max_streak} days ===")
print(f"=== ACTIVE DAYS: {len(daily)} / 630 ===")

# Busiest day
daily_counts = defaultdict(int)
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct).strftime("%Y-%m-%d")
        daily_counts[d] += 1
busiest = max(daily_counts.items(), key=lambda x: x[1])
print(f"=== BUSIEST DAY: {busiest[0]} with {busiest[1]} conversations ===")

# --- Night owl vs early bird ---
night = sum(hourly[h] for h in range(0, 6))
morning = sum(hourly[h] for h in range(6, 12))
afternoon = sum(hourly[h] for h in range(12, 18))
evening = sum(hourly[h] for h in range(18, 24))
print(f"=== TIME OF DAY: Night(0-6)={night}, Morning(6-12)={morning}, Afternoon(12-18)={afternoon}, Evening(18-24)={evening} ===")

# --- Avg conversations per active day ---
avg_per_active_day = len(data) / len(daily) if daily else 0
print(f"=== AVG PER ACTIVE DAY: {avg_per_active_day:.1f} ===")

# --- Title word frequency (top keywords) ---
word_freq = Counter()
stopwords = {"und", "der", "die", "das", "in", "for", "the", "a", "to", "of", "with", "and", "von", "auf", "ein", "eine", "ist", "es", "im", "an", "am", "zu", "bei", "or", "de", "en", "1", "2", "3", "4", "5", "-", "", "my", "me", "i", "it", "its"}
for c in data:
    t = (c.get("title", "") or "").lower()
    words = t.replace("-", " ").split()
    for w in words:
        w = w.strip(".,!?:;()[]{}\"'")
        if len(w) > 2 and w not in stopwords:
            word_freq[w] += 1
print("=== TOP TITLE KEYWORDS ===")
for w, cnt in word_freq.most_common(25):
    print(f"  {w}: {cnt}")
