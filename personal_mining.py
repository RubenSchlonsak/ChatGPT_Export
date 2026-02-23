#!/usr/bin/env python3
"""Deep personal mining from ALL conversations - work AND personal."""
import json, datetime, re, sys
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding='utf-8')

with open(r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\conversations.json", "r", encoding="utf-8") as f:
    data = json.load(f)

result = {}

# ──────────────────────────────────────────────────
# 1. ALL conversation titles + first user msg for deep categorization
# ──────────────────────────────────────────────────
def get_first_user_msg(conv, max_chars=500):
    mapping = conv.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role") == "user":
            parts = msg.get("content", {}).get("parts", [])
            for p in parts:
                if isinstance(p, str) and len(p) > 5:
                    return p[:max_chars]
    return ""

def get_all_user_text(conv, max_chars=2000):
    mapping = conv.get("mapping", {})
    texts = []
    total = 0
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role") == "user":
            parts = msg.get("content", {}).get("parts", [])
            for p in parts:
                if isinstance(p, str):
                    texts.append(p[:500])
                    total += len(p[:500])
                    if total > max_chars:
                        return " ".join(texts)
    return " ".join(texts)

# ──────────────────────────────────────────────────
# 2. BROAD TOPIC CATEGORIES (including personal)
# ──────────────────────────────────────────────────
categories = {
    "Kochen & Rezepte": ["rezept", "kochen", "backen", "kuchen", "essen", "gericht", "zutaten", "cooking", "recipe", "food", "meal"],
    "Fitness & Sport": ["fitness", "training", "sport", "workout", "gym", "laufen", "running", "joggen", "muskel", "cardio", "übung", "exercise", "surfen", "surf", "schwimmen"],
    "Gaming": ["game", "gaming", "spiel", "steam", "ps5", "playstation", "xbox", "nintendo", "twitch", "fortnite", "minecraft", "zelda", "rpg", "gamer"],
    "Musik": ["musik", "music", "spotify", "song", "playlist", "album", "gitarre", "guitar", "piano", "klavier", "beat", "synthesizer"],
    "Filme & Serien": ["film", "movie", "serie", "netflix", "amazon prime", "disney", "kino", "cinema", "streaming", "anime"],
    "Reisen": ["reise", "urlaub", "flug", "hotel", "travel", "trip", "vacation", "booking", "airbnb", "destination", "strand", "beach"],
    "Gesundheit": ["gesundheit", "arzt", "doctor", "medikament", "therapie", "krankheit", "symptom", "health", "wellness", "schlaf", "sleep", "stress", "mental"],
    "Finanzen & Investment": ["aktie", "stock", "invest", "etf", "krypto", "crypto", "bitcoin", "geld", "money", "budget", "gehalt", "salary", "steuer", "tax", "immobilie", "sparplan", "depot"],
    "Shopping & Produkte": ["kaufen", "bestellen", "amazon", "produkt", "review", "vergleich", "empfehlung", "recommend", "preis", "angebot", "deal"],
    "Auto & Mobilität": ["auto", "car", "fahrzeug", "führerschein", "tanken", "werkstatt", "reifen", "e-auto", "tesla", "fahren", "motorrad"],
    "Wohnung & Haushalt": ["wohnung", "apartment", "umzug", "möbel", "ikea", "renovier", "putzen", "haushalt", "miet", "einricht", "deko"],
    "Beziehung & Sozial": ["beziehung", "freund", "partner", "date", "dating", "liebe", "geschenk", "gift", "geburtstag", "birthday", "hochzeit", "wedding", "familie", "family"],
    "Haustiere": ["hund", "katze", "dog", "cat", "haustier", "pet", "aquarium", "fisch", "tierarzt", "vet"],
    "Mode & Style": ["kleidung", "outfit", "fashion", "style", "schuhe", "shoes", "frisur", "bart", "haircut", "tattoo"],
    "Fotografie": ["foto", "photo", "kamera", "camera", "photoshop", "lightroom", "bildbearbeitung", "drohne", "drone"],
    "DIY & Maker": ["3d druck", "3d print", "löten", "solder", "basteln", "diy", "werkzeug", "tool", "holz", "wood", "handwerk"],
    "Sprachen lernen": ["englisch lernen", "deutsch lernen", "vokabel", "grammatik", "übersetzen", "translat", "sprachkurs", "duolingo"],
    "Bewerbung & Karriere": ["bewerbung", "lebenslauf", "cv", "resume", "jobsuche", "interview", "vorstellungsgespräch", "career", "gehalt", "promotion"],
    "Rechtliches": ["vertrag", "contract", "recht", "gesetz", "anwalt", "lawyer", "versicher", "insurance", "kündig", "klausel"],
    "Texte & Schreiben": ["brief", "email", "letter", "formulier", "schreiben", "text", "korrektur", "proofread", "überarbeit", "umschreib"],
    "Bildung & Lernen": ["lernen", "kurs", "tutorial", "erkläre", "explain", "verstehen", "understand", "beispiel", "example"],
    "KI & ChatGPT": ["chatgpt", "gpt", "prompt", "ai tool", "midjourney", "dall-e", "claude", "copilot", "ki tool", "llm"],
    "Smart Home": ["smart home", "homeassistant", "alexa", "zigbee", "mqtt", "iot", "automation", "raspberry pi"],
    "Philosophie & Meinungen": ["meinung", "opinion", "ethik", "philosophie", "debatt", "argument", "diskussion", "gesellschaft", "politik"],
}

cat_counts = defaultdict(int)
cat_titles = defaultdict(list)
uncategorized = []

for c in data:
    title = (c.get("title", "") or "").lower()
    first_msg = get_first_user_msg(c).lower()
    combined = title + " " + first_msg
    
    matched = False
    for cat, keywords in categories.items():
        if any(kw in combined for kw in keywords):
            cat_counts[cat] += 1
            if len(cat_titles[cat]) < 5:
                cat_titles[cat].append(c.get("title", "?"))
            matched = True
            break  # only first match
    
    if not matched:
        uncategorized.append(c.get("title", "?"))

result["personal_categories"] = dict(sorted(cat_counts.items(), key=lambda x: -x[1]))
result["personal_category_examples"] = {k: v for k, v in cat_titles.items()}
result["uncategorized_count"] = len(uncategorized)

# Sample some uncategorized titles to understand them
result["uncategorized_sample"] = uncategorized[:30]

# ──────────────────────────────────────────────────
# 3. PERSONAL INTERESTS word frequency (title + first msg)
# ──────────────────────────────────────────────────
all_words = Counter()
stopwords = {
    "und", "der", "die", "das", "in", "for", "the", "a", "to", "of", "with", "and",
    "von", "auf", "ein", "eine", "ist", "es", "im", "an", "am", "zu", "bei", "or",
    "de", "en", "my", "me", "ich", "it", "its", "this", "that", "was", "are", "has",
    "wie", "can", "you", "how", "what", "does", "nicht", "aus", "nach", "über", "als",
    "werden", "wird", "hat", "haben", "sein", "dem", "den", "des", "sich", "auch",
    "aber", "wenn", "noch", "nur", "dann", "hier", "da", "so", "wo", "wir", "sie",
    "mir", "mich", "dein", "deine", "mal", "bitte", "new", "chat", "erstell",
    "help", "please", "write", "create", "", "gibt", "gibt's", "using", "make",
}
for c in data:
    title = (c.get("title", "") or "").lower()
    words = re.findall(r"\b[a-zäöüß]{3,}\b", title)
    for w in words:
        if w not in stopwords:
            all_words[w] += 1
result["top_100_words"] = dict(all_words.most_common(100))

# ──────────────────────────────────────────────────
# 4. LONGEST conversations with actual content snippets
# ──────────────────────────────────────────────────
conv_meta = []
for c in data:
    mapping = c.get("mapping", {})
    msg_count = 0
    total_chars = 0
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role", "") in ("user", "assistant"):
            msg_count += 1
            parts = msg.get("content", {}).get("parts", [])
            for p in parts:
                if isinstance(p, str):
                    total_chars += len(p)
    
    ct = c.get("create_time", 0)
    date_str = datetime.datetime.fromtimestamp(ct).strftime("%Y-%m-%d") if ct else "?"
    
    conv_meta.append({
        "title": c.get("title", "?"),
        "date": date_str,
        "msgs": msg_count,
        "chars": total_chars,
        "first_msg": get_first_user_msg(c, 200),
    })

conv_meta.sort(key=lambda x: -x["chars"])
result["top_10_conversations"] = conv_meta[:10]

# ──────────────────────────────────────────────────
# 5. Emotional/question patterns
# ──────────────────────────────────────────────────
question_convs = 0
explain_convs = 0
create_convs = 0
fix_convs = 0
review_convs = 0
translate_convs = 0

for c in data:
    title = (c.get("title", "") or "").lower()
    first_msg = get_first_user_msg(c).lower()
    combined = title + " " + first_msg
    
    if any(w in combined for w in ["?", "warum", "wieso", "why", "wie geht", "how to", "was ist", "what is", "erkläre", "explain"]):
        question_convs += 1
    if any(w in combined for w in ["erstell", "create", "schreib", "write", "generier", "generate", "mach", "make", "baue", "build"]):
        create_convs += 1
    if any(w in combined for w in ["fix", "fehler", "error", "bug", "problem", "funktioniert nicht", "doesn't work", "geht nicht", "debug"]):
        fix_convs += 1
    if any(w in combined for w in ["review", "überprüf", "check", "bewert", "korrektur", "proofread", "feedback"]):
        review_convs += 1
    if any(w in combined for w in ["übersetz", "translat", "auf englisch", "auf deutsch", "in english", "in german"]):
        translate_convs += 1

result["usage_patterns"] = {
    "Fragen & Erklärungen": question_convs,
    "Erstellen & Generieren": create_convs,
    "Fehler & Debugging": fix_convs,
    "Review & Korrektur": review_convs,
    "Übersetzungen": translate_convs,
}

# ──────────────────────────────────────────────────
# 6. Time patterns - night owl analysis
# ──────────────────────────────────────────────────
late_night = []  # after 23h or before 5h
for c in data:
    ct = c.get("create_time")
    if ct:
        d = datetime.datetime.fromtimestamp(ct)
        if d.hour >= 23 or d.hour < 5:
            late_night.append({
                "title": c.get("title", "?"),
                "time": d.strftime("%Y-%m-%d %H:%M"),
                "hour": d.hour,
            })
result["late_night_sessions"] = len(late_night)
result["late_night_samples"] = late_night[:10]

# ──────────────────────────────────────────────────
# 7. Specific personal detail extraction
# ──────────────────────────────────────────────────
# Look for mentions of specific personal things in titles
personal_signals = {
    "Surfing": ["surf", "wellenreit", "wave"],
    "3D Printing": ["3d druck", "3d print", "fdm", "filament", "prusa", "bambu"],
    "Electronics/Maker": ["löten", "pcb", "platine", "kicad", "breadboard", "schaltung"],
    "Flutter/Mobile": ["flutter", "dart", "mobile app", "android app", "ios app"],
    "Cooking": ["rezept", "kochen", "recipe", "backen", "gericht"],
    "Music": ["spotify", "musik", "playlist", "song"],
    "Photography": ["foto", "kamera", "drohne", "photo"],
    "Smart Home": ["smart home", "homeassistant", "raspberry", "mqtt", "zigbee"],
    "Cycling": ["fahrrad", "bike", "cycling", "radfahren", "e-bike"],
    "Writing/LaTeX": ["latex", "overleaf", "paper schreiben", "abstract"],
    "Travel": ["reise", "urlaub", "flug", "hotel", "trip"],
    "Fitness": ["training", "workout", "gym", "sport", "fitness"],
    "Coffee/Tea": ["kaffee", "coffee", "espresso", "tee", "tea"],
    "Whisky/Beer": ["whisky", "bier", "beer", "wein", "wine", "cocktail"],
    "Gardening": ["garten", "garden", "pflanze", "plant", "blume"],
}

hobby_counts = {}
for hobby, keywords in personal_signals.items():
    count = 0
    for c in data:
        title = (c.get("title", "") or "").lower()
        first_msg = get_first_user_msg(c).lower()
        if any(kw in title or kw in first_msg for kw in keywords):
            count += 1
    if count > 0:
        hobby_counts[hobby] = count
result["hobbies_detected"] = dict(sorted(hobby_counts.items(), key=lambda x: -x[1]))

# ──────────────────────────────────────────────────
# 8. People/names mentioned frequently
# ──────────────────────────────────────────────────
# Look for @mentions or proper nouns in German format
name_patterns = Counter()
for c in data:
    title = c.get("title", "") or ""
    # capitalized words that could be names
    words = re.findall(r"\b[A-ZÄÖÜ][a-zäöüß]{2,15}\b", title)
    for w in words:
        if w not in {"Der", "Die", "Das", "Ein", "Eine", "Und", "Oder", "Mit", "Von", "Für", "Auf", "Aus", "Über", "Nach", "Vor", "Zwischen", "Unter", "Ohne", "Gegen", "Durch", "The", "And", "For", "New", "How", "What", "This", "That", "Chat", "Help", "Edge", "Smart", "Paper", "Review", "Create", "Write", "Design", "Code", "Test", "Setup", "Build", "Model", "Data", "App", "Web", "Server", "Error", "Fix", "Bug", "Update", "Check", "Add", "Remove", "Move", "Set", "Get", "Make", "Run", "Use", "Open", "Close", "Save", "Load", "Read", "Send", "Find", "Show", "Hide", "Start", "Stop", "Play", "Next", "Back", "Home", "Page", "List", "View", "Form", "Table", "File", "Folder", "Image", "Link", "Text", "Note", "Key", "Log", "Sensor", "Daten", "Analyse", "Bewertung", "Overview", "Research", "Anfrage", "Erklärung", "Ideen", "Erstellen", "Fehlerbehebung", "Insole", "Arduino", "Flutter", "Python", "Docker", "Linux", "LaTeX", "Thesis", "Latex", "Request", "Intelligenter", "Sicherheitsschuh"}:
            name_patterns[w] += 1

result["possible_names"] = dict(name_patterns.most_common(20))

# ──────────────────────────────────────────────────
# 9. Unique conversation titles sample (interesting ones)
# ──────────────────────────────────────────────────
interesting_titles = []
boring_keywords = ["har", "edge", "esp32", "ble", "sensor", "imu", "paper", "latex", "code", "error", "fix", "bug"]
for c in data:
    title = c.get("title", "") or ""
    title_lower = title.lower()
    if title and not any(kw in title_lower for kw in boring_keywords) and len(title) > 8:
        interesting_titles.append(title)

result["non_work_titles_sample"] = interesting_titles[:50]

# ──────────────────────────────────────────────────
# 10. Attachment / image usage
# ──────────────────────────────────────────────────
image_convs = 0
file_convs = 0
for c in data:
    mapping = c.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg and msg.get("author", {}).get("role") == "user":
            content = msg.get("content", {})
            ct = content.get("content_type", "")
            parts = content.get("parts", [])
            for p in parts:
                if isinstance(p, dict):
                    if p.get("content_type") == "image_asset_pointer":
                        image_convs += 1
                    elif "asset_pointer" in str(p):
                        file_convs += 1

result["image_uploads"] = image_convs
result["file_uploads"] = file_convs

# ──────────────────────────────────────────────────
# 11. GPT Plugins/Tools used
# ──────────────────────────────────────────────────  
tool_usage = Counter()
for c in data:
    mapping = c.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg:
            author = msg.get("author", {})
            if author.get("role") == "tool":
                tool_name = author.get("name", "unknown")
                tool_usage[tool_name] += 1
            # Also check for tool calls in assistant messages
            md = msg.get("metadata", {})
            if md.get("invoked_plugin"):
                plugin = md["invoked_plugin"].get("namespace", "unknown")
                tool_usage[plugin] += 1

result["tools_used"] = dict(tool_usage.most_common(15))

# ──────────────────────────────────────────────────
# 12. Canvas/Artifacts usage
# ──────────────────────────────────────────────────
canvas_convs = 0
for c in data:
    mapping = c.get("mapping", {})
    for nid, node in mapping.items():
        msg = node.get("message")
        if msg:
            md = msg.get("metadata", {})
            if md.get("canvas"):
                canvas_convs += 1
                break

result["canvas_conversations"] = canvas_convs

with open(r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\personal_deep.json", "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print("DONE")
print(f"Personal categories found: {len(cat_counts)}")
print(f"Uncategorized: {len(uncategorized)}")
print(f"Hobbies detected: {len(hobby_counts)}")
print(f"Late night sessions: {len(late_night)}")
print(f"Image uploads: {image_convs}")
print(f"Tools used: {len(tool_usage)}")
