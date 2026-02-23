#!/usr/bin/env python3
"""
ChatGPT conversations.json → Compact LLM Context Extractor

Extracts work/research-relevant conversations from a ChatGPT export,
groups them by theme, and writes compact Markdown files suitable
as LLM context.

Target output: ~30 MB total across all files.
"""

import json
import os
import re
import datetime
import sys
from collections import defaultdict

# ─── Configuration ────────────────────────────────────────────────────

INPUT_FILE = r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\conversations.json"
OUTPUT_DIR = r"c:\Users\rs280\OneDrive\Desktop\GPT-Json\output"

# Max characters per assistant message (to control output size)
# ~1500 chars keeps good detail while hitting ~30MB target
MAX_ASSISTANT_MSG_CHARS = 2000
MAX_USER_MSG_CHARS = 800

# ─── Topic Definitions ───────────────────────────────────────────────

# Each topic: (filename, display_name, keyword_lists)
# A conversation matches if title OR first user message contains keywords
TOPICS = [
    (
        "01_edge_ai_har",
        "Edge-AI & Human Activity Recognition",
        [
            "edge ai", "edge-ai", "edgeai", "har ", "human activity recognition",
            "activity recognition", "aktivitätserkennung", "tinyml", "tiny ml",
            "on-device", "on device", "microcontroller", "quantization",
            "quantisierung", "inference", "1d cnn", "convlstm", "deepconv",
            "sliding window", "segmentation", "feature extraction",
            "merkmalsextraktion", "personalization", "calibration",
            "self-learning", "selbstlernend", "continual learning",
            "federated learning", "transfer learning", "model comparison",
            "modellvergleich", "taxonomy", "taxonomie", "preprocessing",
            "vorverarbeitung", "rtos", "freertos", "deployment",
            "cloud edge hybrid", "latency", "latenz", "energy consumption",
            "energieverbrauch", "edge foundation", "pipeline",
            "shallow ml", "deep learning for har", "gnn", "gru",
            "harresn", "tinyhar", "mobilenet", "squeezenet",
            "confusion matrix", "f1 score", "accuracy",
            "aktivität", "sturzerkennung", "fall detection",
            "gait detection", "ganganalyse", "gait cycle",
            "sturzklassifikation", "sturzaufnahme",
        ],
    ),
    (
        "02_smart_insoles_footwear",
        "Smart Insoles & Footwear",
        [
            "smart insole", "insole", "einlegesohle", "sohle",
            "smart shoe", "smart footwear", "smartfootwear",
            "footwear", "foot interface", "fußinterface",
            "fußgeste", "fußsteuerung", "foot-interface",
            "surfsole", "capsole", "onlyfeet",
            "sensorfolie", "sensorik", "sensorsohle",
            "kapazitiv", "capacitive", "mpr121",
            "drucksensor", "pressure sensor",
            "brandsohle", "einlage", "schuheinlage",
            "prototyp", "prototype", "tpu-sohle",
            "3d druck sensor", "3d-druck sensor",
            "multimodal", "multi-sensor",
            "untergrund", "surface identification",
            "haptisch", "vibration", "haptic",
        ],
    ),
    (
        "03_paper_publications",
        "Paper-Schreiben & Publikationen",
        [
            "paper", "imwut", "ubicomp", "chi ", "chi2", "iwoar",
            "submission", "einreichung", "review", "reviewer",
            "camera ready", "related work", "abstract",
            "introduction", "methodology", "discussion",
            "conclusion", "survey", "literature review",
            "literaturübersicht", "bibtex", "citation",
            "zitieren", "zitation", "quellen",
            "manuscript", "manuskript", "overleaf",
            "acm", "latex", "conference", "konferenz",
            "journal", "poster", " dis ", "conversations 2025",
            "fabrication research", "teaser image",
            "co-autor", "ko-autor", "autorenreihenfolge",
            "publication", "publikation", "veröffentlichung",
            "early reject", "weak accept", "prisma",
            "contributions", "section", "chapter",
            "kapitel", "appendix",
        ],
    ),
    (
        "04_sensor_hardware",
        "Sensor-Hardware & Firmware",
        [
            "esp32", "esp32-s3", "esp32-p4", "arduino",
            "teensy", "imu", "bmi270", "bmi088",
            "lsm6d", "icm-20948", "bno08", "qmi8658",
            "mpu6050", "ble ", "bluetooth",
            "platformio", "firmware", "i2c", "spi",
            "gpio", "adc", "interrupt",
            "sampling", "abtastrate", "abtastfrequenz",
            "sample rate", "nimble", "cbor",
            "akku", "battery", "lipo",
            "pcb", "breakout", "kicad",
            "stecker", "connector", "pitch",
            "display", "lcd", "oled",
            "ppg", "ecg", "bcg", "oximeter",
            "heart rate", "herzfrequenz", "herzrate",
            "snr", "noise", "accelerometer",
            "gyroscope", "magnetometer",
            "sensortile", "nordic", "thingy",
            "jetson", "orin", "hailo",
            "adafruit", "qt py", "nrf",
            "sd-karte", "sd karte",
        ],
    ),
    (
        "05_dissertation",
        "Promotion & Dissertation",
        [
            "promotion", "dissertation", "diss ",
            "fortschrittsbericht", "promotionsausschuss",
            "kumulative", "gutachter", "betreuer",
            "forschungslücke", "wisszeitvg",
            "befristung", "karriere", "career",
            "auslandsaufenthalt", "forschungsaufenthalt",
            "research stay", "cornell", "kaist",
            "lfba", "professur", "habilitation",
            "forschungsprofil", "research profile",
            "paper ideen", "paper-ideen",
            "innovative paper", "schnelle paper",
            "meta-paper", "forschungsschutz",
            "sichtbarkeit", "output",
            "priorisierung", "simultane",
        ],
    ),
    (
        "06_teaching_supervision",
        "Lehre & Betreuung",
        [
            "thesis", "bachelor", "supervision",
            "betreuung", "verteidigung", "defense",
            "praktikum", "laboreinführung",
            "bewertung", "berichtsbewertung",
            "abgabe", "musterlösung",
            "studenten", "sws",
            "lehrveranstaltung", "klausur",
            "prüfung", "notenkorrektur",
            "plagiat", "fragenkatalog",
            "kickoff meeting", "milestone",
        ],
    ),
    (
        "07_research_ideas",
        "Forschungsideen & Konzepte",
        [
            "pohc", "proof of human",
            "blockchain", "posthumous ai",
            "alignment", "agency",
            "delegation", "epistemic",
            "bialign", "prompt as power",
            "llm delegation", "machtmodell",
            "roboterkontrolle", "hackathon",
            "ki und bewusstsein", "llm und bewusstsein",
            "kontrollierte ki", "risiken",
            "autonome agenten", "agentenarchitektur",
            "closed-loop", "antizipativ",
            "diffusion für har", "token basiert",
            "llm sensor", "llm imu",
            "chatbot forschung", "llm als judge",
        ],
    ),
    (
        "08_infrastructure_devops",
        "Infrastruktur & DevOps",
        [
            "docker", "gitlab", "ci/cd",
            "sensorhub", "sensor hub", "datahub",
            "cloudflare", "tunnel",
            "minio", "fastapi", "streamlit",
            "flask", "backend", "frontend",
            "microservice", "kubernetes", "ingress",
            "redis", "prometheus",
            "deployment", "hosting",
            "domain", "github pages",
            "server", "homeserver",
        ],
    ),
    (
        "09_project_proposals",
        "Projektanträge & Forschungsprojekte",
        [
            "projektantrag", "projektbeschreibung",
            "arbeitspakete", "arbeitspaket",
            "zwischenbericht", "safe ",
            "safe-modell", "survita",
            "cardio_hope", "glycosol", "glucosol",
            "kit projekt", "cphs",
            "5g campus", "robofamily",
            "feuerwehr", "sicherheitsschuh",
            "safety shoe", "safety footwear",
        ],
    ),
    (
        "10_academic_communication",
        "Akademische Kommunikation & E-Mails",
        [
            "e-mail formulierung", "email formulierung",
            "mail draft", "email draft",
            "professionelle e-mail", "professioneller",
            "anfrage formulierung", "nachricht formulieren",
            "meeting request", "meeting confirmation",
            "terminbestätigung", "einladung",
            "absage", "co-author invitation",
            "collaboration", "zusammenarbeit",
            "out of office", "statusupdate",
        ],
    ),
]

# Keywords that indicate a conversation is NOT work-related
EXCLUDE_KEYWORDS = [
    "gibson", "fender", "les paul", "stratocaster", "telecaster",
    "prs ", "gitarre verkaufen", "pickguard", "humbucker",
    "pickup", "tremolo", "bigsby", "headstock", "tuner",
    "hummingbird", "es-335", "es-345", "es-355", "es-125",
    "sg deluxe", "melody maker", "dove", "jaguar",
    "guitar", "gitarrentab", "strat ", "lemon oil",
    "bund ", "bunddraht", "fräser", "fräse",
    # Gaming
    "elder scrolls", "eso ", "monster hunter", "borderlands",
    "guild wars", "nekromant", "charge blade", "blizzard",
    "battle.net", "diablo",
    # Personal / Dating
    "c-date", "poppen", "dating", "flirt",
    "interesse paar", "niveauvoller kontakt",
    # Food / Health personal
    "gyros", "grillen", "abnehmen", "hornhaut",
    "verdauung", "neurodermitis", "herpes",
    "hautausschlag", "augenlid", "shiba",
    "orchidee", "teppich",
    # Cars (except when about sensors in cars)
    "golf 7", "golf 12v", "renault megane", "polo 1.0",
    "geräusch bei kurvenfahrt", "batterie anschließen",
    "zahnriemen", "1.2 tsi", "1.2 tce",
    # Finance personal
    "aktie", "trade republik", "xrp", "bitcoin",
    "d-wave", "biontech",
    # Home / DIY non-work
    "tischdecke", "küche", "elektroinstallation",
    "unkraut", "rasenmäher", "klimaanlage",
    "daikin", "werkzeug", "cnc", "holz",
    "möbel", "schrank", "ikea", "teppich",
    "werkstatt", "bauwagen",
    # Shopping / logistics
    "aliexpress", "mouser paket", "rücksendung",
    "paketstatus", "dhl express", "gls",
    # Entertainment (non-work)
    "anime", "gta poster", "wappen", "lithophane",
    "legomännchen", "south park", "meme",
    "tommy emmanuel", "bluegrass",
    "martin d-", "hd-28", "d-28", "d-35",
    # Household
    "waschmaschine", "brötchen backen", "stromverbrauch brötchen",
    "fugenreinigung", "blitzer",
    # Misc personal
    "kinder aussehen", "geburtstagsgrüße",
    "weihnachtskarte", "weihnachtsnachricht",
    "freundschaftsanfrage", "abschiedsbrief",
    "song text", "musiktext", "playlist",
    "instagram nische", "youtube banner",
]


def is_relevant(title_lower, first_user_msg_lower):
    """Check if a conversation is work/research relevant."""
    combined = title_lower + " " + first_user_msg_lower

    # Check exclusion first
    for kw in EXCLUDE_KEYWORDS:
        if kw in title_lower:
            return False

    # Check inclusion via topic keywords
    for _, _, keywords in TOPICS:
        for kw in keywords:
            if kw in combined:
                return True

    # Also include if title contains common academic/work patterns
    academic_patterns = [
        "forschung", "research", "wissenschaft", "studie",
        "analyse", "konzept", "framework", "architektur",
        "evaluation", "experiment", "versuch",
        "algorithm", "model", "modell",
        "daten", "data", "csv", "json",
        "code", "script", "skript",
        "fehler", "fix", "debug",
        "app ", "flutter", "react",
    ]
    for p in academic_patterns:
        if p in title_lower:
            return True

    return False


def classify_topic(title_lower, content_lower):
    """Classify a conversation into topic(s). Returns list of topic filenames."""
    combined = title_lower + " " + content_lower[:2000]
    matched = []

    for filename, _, keywords in TOPICS:
        for kw in keywords:
            if kw in combined:
                matched.append(filename)
                break

    if not matched:
        matched.append("11_other_work")

    return matched


def extract_messages(mapping):
    """Extract ordered messages from the conversation mapping (tree structure)."""
    if not mapping:
        return []

    # Find root node (no parent)
    root_id = None
    for node_id, node in mapping.items():
        if node.get("parent") is None:
            root_id = node_id
            break

    if not root_id:
        return []

    # Walk the tree following first child path
    messages = []
    current_id = root_id
    visited = set()

    while current_id and current_id not in visited:
        visited.add(current_id)
        node = mapping.get(current_id)
        if not node:
            break

        msg = node.get("message")
        if msg:
            author = msg.get("author", {}).get("role", "")
            content = msg.get("content", {})
            content_type = content.get("content_type", "")

            if author in ("user", "assistant") and content_type == "text":
                parts = content.get("parts", [])
                text_parts = []
                for p in parts:
                    if isinstance(p, str) and p.strip():
                        text_parts.append(p.strip())

                if text_parts:
                    full_text = "\n".join(text_parts)
                    messages.append({
                        "role": author,
                        "text": full_text,
                    })

        # Follow children (take the first/main branch)
        children = node.get("children", [])
        if children:
            current_id = children[-1]  # Usually the latest/main branch
        else:
            break

    return messages


def truncate_text(text, max_chars):
    """Truncate text to max_chars, cutting at sentence boundaries."""
    if len(text) <= max_chars:
        return text

    # Try to cut at sentence boundary
    truncated = text[:max_chars]
    last_period = truncated.rfind(".")
    last_newline = truncated.rfind("\n")
    cut_at = max(last_period, last_newline)

    if cut_at > max_chars * 0.5:
        return truncated[:cut_at + 1] + "\n[...]"
    return truncated + "\n[...]"


def format_conversation(conv, messages):
    """Format a single conversation as compact markdown."""
    title = conv.get("title", "Untitled")
    create_time = conv.get("create_time", 0)
    if create_time:
        date_str = datetime.datetime.fromtimestamp(create_time).strftime("%Y-%m-%d")
    else:
        date_str = "unknown"

    lines = []
    lines.append(f"### [{date_str}] {title}")
    lines.append("")

    for msg in messages:
        role = msg["role"]
        text = msg["text"]

        if role == "user":
            text = truncate_text(text, MAX_USER_MSG_CHARS)
            lines.append(f"**User:** {text}")
            lines.append("")
        elif role == "assistant":
            text = truncate_text(text, MAX_ASSISTANT_MSG_CHARS)
            lines.append(f"**Assistant:** {text}")
            lines.append("")

    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding='utf-8')

    print("Loading conversations.json...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Loaded {len(data)} conversations.")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Collect conversations by topic
    topic_conversations = defaultdict(list)
    skipped = 0
    included = 0
    total_chars = 0

    for i, conv in enumerate(data):
        if i % 100 == 0:
            print(f"Processing {i}/{len(data)}...")

        title = conv.get("title", "") or ""
        title_lower = title.lower()
        mapping = conv.get("mapping", {})

        # Extract messages
        messages = extract_messages(mapping)

        # Get first user message for relevance check
        first_user_msg = ""
        for msg in messages[:5]:
            if msg["role"] == "user":
                first_user_msg = msg["text"][:500]
                break

        if not is_relevant(title_lower, first_user_msg.lower()):
            skipped += 1
            continue

        included += 1

        # Classify into topics
        content_sample = " ".join(m["text"][:300] for m in messages[:6])
        topics = classify_topic(title_lower, content_sample.lower())

        # Format the conversation
        formatted = format_conversation(conv, messages)
        total_chars += len(formatted)

        # Add to each matched topic
        for topic in topics:
            topic_conversations[topic].append((conv.get("create_time", 0), formatted))

    print(f"\nIncluded: {included}, Skipped: {skipped}")
    print(f"Estimated total size: {total_chars / 1024 / 1024:.1f} MB")

    # Write topic files
    topic_display_names = {fn: dn for fn, dn, _ in TOPICS}
    topic_display_names["11_other_work"] = "Sonstige Arbeitsrelevante Konversationen"

    file_sizes = {}

    for topic_file, conversations in sorted(topic_conversations.items()):
        # Sort by date (oldest first)
        conversations.sort(key=lambda x: x[0])

        display_name = topic_display_names.get(topic_file, topic_file)
        filepath = os.path.join(OUTPUT_DIR, f"{topic_file}.md")

        content_lines = [
            f"# {display_name}",
            "",
            f"*{len(conversations)} Konversationen aus ChatGPT-Export*",
            "",
            "---",
            "",
        ]

        for _, formatted in conversations:
            content_lines.append(formatted)

        content = "\n".join(content_lines)
        file_sizes[topic_file] = len(content)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"  {topic_file}.md: {len(conversations)} conversations, {len(content)/1024:.0f} KB")

    # Write index file
    write_index(topic_conversations, topic_display_names, file_sizes)

    total_size = sum(file_sizes.values())
    print(f"\nTotal output size: {total_size / 1024 / 1024:.1f} MB")
    print(f"Output written to: {OUTPUT_DIR}")


def write_index(topic_conversations, topic_display_names, file_sizes):
    """Write the index/overview file."""
    lines = [
        "# ChatGPT Knowledge Base – Forschung & Arbeit",
        "",
        "Extrahiert aus ChatGPT-Konversationen (Juli 2024 – Feb 2026).",
        "Gefiltert auf Promotions- und Arbeitsrelevante Inhalte.",
        "",
        "## Forscherprofil (aus Konversationen abgeleitet)",
        "",
        "- **Position:** Wissenschaftlicher Mitarbeiter / LfbA an der TH Lübeck",
        "- **Promotionsthema:** Edge-AI für Human Activity Recognition (HAR) mit Smart Insoles",
        "- **Forschungsbereiche:** Edge-AI, HAR, Smart Footwear, Sensor-Integration, TinyML",
        "- **Hardware-Fokus:** ESP32-S3, IMU-Sensoren (BMI270, LSM6DSV16X), kapazitive Sensoren (MPR121)",
        "- **Prototypen:** SurfSole, ATS Insole, kapazitive Sensorfolie",
        "- **Ziel-Konferenzen:** IMWUT/UbiComp, CHI, iWOAR, DIS, ISWC",
        "- **Lehre:** Computernetze, Programmieren, HCI-Praktikum",
        "- **Betreuung:** Bachelor-/Masterarbeiten zu HAR, Smart Footwear, Edge-AI",
        "",
        "## Themenübersicht",
        "",
        "| Datei | Thema | Konversationen | Größe |",
        "|-------|-------|----------------|-------|",
    ]

    total_convs = 0
    for topic_file in sorted(topic_conversations.keys()):
        display_name = topic_display_names.get(topic_file, topic_file)
        n_convs = len(topic_conversations[topic_file])
        size_kb = file_sizes.get(topic_file, 0) / 1024
        total_convs += n_convs
        lines.append(f"| `{topic_file}.md` | {display_name} | {n_convs} | {size_kb:.0f} KB |")

    total_size_mb = sum(file_sizes.values()) / 1024 / 1024
    lines.append(f"| **Gesamt** | | **{total_convs}** | **{total_size_mb:.1f} MB** |")

    lines.extend([
        "",
        "## Nutzung als LLM-Kontext",
        "",
        "Diese Dateien können einzeln oder zusammen als Kontext an LLMs gegeben werden:",
        "",
        "- **Für Paper-Schreiben:** `03_paper_publications.md` + `01_edge_ai_har.md`",
        "- **Für Hardware-Fragen:** `04_sensor_hardware.md` + `02_smart_insoles_footwear.md`",
        "- **Für Promotionsplanung:** `05_dissertation.md` + `07_research_ideas.md`",
        "- **Für Lehre:** `06_teaching_supervision.md`",
        "- **Für Infrastruktur:** `08_infrastructure_devops.md`",
        "",
        "## Zeitlicher Verlauf",
        "",
        "- **Jul–Sep 2024:** Beginn Smart Shoe / SurfSole Prototyping, erste Paper-Entwürfe",
        "- **Okt–Dez 2024:** Edge-AI HAR Literaturreview, ESP32 BLE Integration, Flutter App",
        "- **Jan–Mär 2025:** IMWUT-Einreichung, Taxonomie, Edge-AI Schwerpunkt",
        "- **Apr–Jun 2025:** Survey Paper, Smart Footwear Marktanalyse, IMWUT Feedback",
        "- **Jul–Sep 2025:** iWOAR Paper, Prototypen-Verbesserung, Poster",
        "- **Okt–Dez 2025:** CHI Submission, Kapazitive Sensoren, Sturzerkennung",
        "- **Jan–Feb 2026:** CHI Poster, Fabrication Research, AktiDia Paper",
        "",
    ])

    filepath = os.path.join(OUTPUT_DIR, "00_index.md")
    content = "\n".join(lines)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  00_index.md: overview, {len(content)/1024:.0f} KB")


if __name__ == "__main__":
    main()
