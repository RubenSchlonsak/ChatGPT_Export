#!/usr/bin/env python3
"""Extract deeper analytics from conversations.json."""
import json, datetime, os, sys, re
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding='utf-8')

with open(r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\conversations.json", "r", encoding="utf-8") as f:
    data = json.load(f)

result = {}

# ─── 1. Heatmap: day-of-week × hour ───
heatmap = {}
for dow in range(7):
    for h in range(24):
        heatmap[f"{dow}-{h}"] = 0
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct)
        heatmap[f"{d.weekday()}-{d.hour}"] += 1
result["heatmap"] = heatmap

# ─── 2. Language detection (better) ───
de_count = 0
en_count = 0
mixed_count = 0
for c in data:
    mapping = c.get("mapping", {})
    sample_text = ""
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role") == "user":
            content = msg.get("content", {})
            parts = content.get("parts", [])
            for p in parts:
                if isinstance(p, str) and len(p) > 20:
                    sample_text = p[:500]
                    break
            if sample_text:
                break
    if not sample_text:
        mixed_count += 1
        continue
    de_words = ["ich", "und", "der", "die", "das", "ein", "eine", "ist", "nicht", "mit", "auf", "für", "von", "auch", "noch", "wie", "kann", "aber", "wenn", "oder", "bitte", "gibt", "habe", "wurde", "werden"]
    en_words = ["the", "and", "for", "you", "this", "that", "with", "have", "from", "are", "was", "not", "can", "but", "what", "how", "would", "should", "could", "please", "using", "want", "need", "create"]
    lower = sample_text.lower()
    words = re.findall(r"\b\w+\b", lower)
    de_score = sum(1 for w in words if w in de_words)
    en_score = sum(1 for w in words if w in en_words)
    if de_score > en_score:
        de_count += 1
    elif en_score > de_score:
        en_count += 1
    else:
        mixed_count += 1
result["language"] = {"de": de_count, "en": en_count, "mixed": mixed_count}

# ─── 3. Conversation length distribution (buckets) ───
length_buckets = {"1-5": 0, "6-10": 0, "11-20": 0, "21-50": 0, "51-100": 0, "100+": 0}
for c in data:
    mapping = c.get("mapping", {})
    count = sum(1 for n in mapping.values() if n.get("message") and n["message"].get("author", {}).get("role", "") in ("user", "assistant"))
    if count <= 5: length_buckets["1-5"] += 1
    elif count <= 10: length_buckets["6-10"] += 1
    elif count <= 20: length_buckets["11-20"] += 1
    elif count <= 50: length_buckets["21-50"] += 1
    elif count <= 100: length_buckets["51-100"] += 1
    else: length_buckets["100+"] += 1
result["length_distribution"] = length_buckets

# ─── 4. Technology/tool mentions ───
tech_keywords = {
    "ESP32": ["esp32", "esp32-s3", "esp32s3"],
    "Python": ["python", "pytorch", "tensorflow", "numpy", "pandas"],
    "Flutter": ["flutter", "dart"],
    "LaTeX": ["latex", "overleaf", "bibtex"],
    "BLE": ["ble", "bluetooth"],
    "IMU": ["imu", "bmi270", "lsm6dsv", "accelerometer", "gyroscope"],
    "TinyML": ["tinyml", "tflite", "edge impulse"],
    "Arduino": ["arduino", "platformio"],
    "React/Web": ["react", "javascript", "html", "css", "nextjs"],
    "Docker/DevOps": ["docker", "kubernetes", "nginx", "linux", "server"],
    "Git": ["git", "github", "gitlab"],
    "CAD/3D": ["fusion 360", "3d druck", "3d print", "cad", "freecad"],
    "PCB/Electronics": ["pcb", "kicad", "schaltplan", "löten", "schematic"],
    "Machine Learning": ["machine learning", "neural network", "cnn", "lstm", "transformer", "deep learning"],
    "Capacitive": ["kapazitiv", "capacitive", "mpr121", "touchsensor"],
}
tech_counts = {}
for tech, keywords in tech_keywords.items():
    count = 0
    for c in data:
        t = (c.get("title", "") or "").lower()
        # also check first user message
        mapping = c.get("mapping", {})
        first_msg = ""
        for nid, node in mapping.items():
            msg = node.get("message")
            if msg and msg.get("author", {}).get("role") == "user":
                parts = msg.get("content", {}).get("parts", [])
                for p in parts:
                    if isinstance(p, str):
                        first_msg = p[:300].lower()
                        break
                if first_msg:
                    break
        combined = t + " " + first_msg
        if any(kw in combined for kw in keywords):
            count += 1
    tech_counts[tech] = count
result["technologies"] = dict(sorted(tech_counts.items(), key=lambda x: -x[1]))

# ─── 5. Weekly conversation counts ───
weekly = defaultdict(int)
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct)
        week = d.strftime("%Y-W%V")
        weekly[week] += 1
sorted_weeks = sorted(weekly.items())
# Find top 5 busiest weeks
top_weeks = sorted(weekly.items(), key=lambda x: -x[1])[:5]
result["top_weeks"] = [{"week": w, "count": c} for w, c in top_weeks]

# ─── 6. Monthly msgs (not just convs) ───
monthly_msgs = defaultdict(lambda: {"user": 0, "assistant": 0})
for c in data:
    ct = c.get("create_time")
    if not ct:
        continue
    month_key = datetime.datetime.fromtimestamp(ct).strftime("%Y-%m")
    mapping = c.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg:
            role = msg.get("author", {}).get("role", "")
            if role in ("user", "assistant"):
                monthly_msgs[month_key][role] += 1
result["monthly_msgs"] = dict(sorted(monthly_msgs.items()))

# ─── 7. Code generation stats ───
code_convs = 0
code_keywords = ["code", "script", "function", "class", "debug", "error", "bug", "fix", "implement", "programmier", "erstell", "schreib"]
for c in data:
    t = (c.get("title", "") or "").lower()
    if any(kw in t for kw in code_keywords):
        code_convs += 1
result["code_conversations"] = code_convs

# ─── 8. Average conversation duration estimate ───
# Use time between first and last message in each conversation
durations = []
for c in data:
    mapping = c.get("mapping", {})
    times = []
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("create_time"):
            times.append(msg["create_time"])
    if len(times) >= 2:
        dur_min = (max(times) - min(times)) / 60
        if dur_min > 0 and dur_min < 1440:  # exclude >24h
            durations.append(dur_min)
avg_dur = sum(durations) / len(durations) if durations else 0
median_dur = sorted(durations)[len(durations)//2] if durations else 0
result["avg_duration_min"] = round(avg_dur, 1)
result["median_duration_min"] = round(median_dur, 1)

# ─── 9. GPT usage over time ───
model_monthly = defaultdict(lambda: defaultdict(int))
for c in data:
    ct = c.get("create_time")
    if not ct:
        continue
    month_key = datetime.datetime.fromtimestamp(ct).strftime("%Y-%m")
    mapping = c.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg:
            m = msg.get("metadata", {}).get("model_slug", "")
            if m:
                model_monthly[month_key][m] += 1
result["model_monthly"] = {k: dict(v) for k, v in sorted(model_monthly.items())}

# ─── 10. Weekend vs Weekday ───
weekday_convs = sum(1 for c in data if c.get("create_time") and datetime.datetime.fromtimestamp(c["create_time"]).weekday() < 5)
weekend_convs = len(data) - weekday_convs
result["weekday_vs_weekend"] = {"weekday": weekday_convs, "weekend": weekend_convs}

# ─── 11. Response ratio (how many user msgs get follow-up questions) ───
multi_turn = sum(1 for mc in [sum(1 for n in c.get("mapping", {}).values() if n.get("message") and n["message"].get("author", {}).get("role") == "user") for c in data] if mc > 3)
result["deep_conversations"] = multi_turn  # convs with >3 user messages

# ─── 12. Title length stats ───
title_lens = [len(c.get("title", "") or "") for c in data]
result["avg_title_length"] = round(sum(title_lens)/len(title_lens), 1) if title_lens else 0

with open(r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\deep_stats2.json", "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
print("DONE")
