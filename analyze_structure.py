import json
import datetime
import sys

sys.stdout.reconfigure(encoding='utf-8')

with open(r'c:\Users\rs280\OneDrive\Desktop\GPT-Json\conversations.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

out = []
out.append(f"Total conversations: {len(data)}")

# Structure of first conversation
c = data[0]
out.append("\n--- First conversation keys ---")
for k,v in c.items():
    if k == 'mapping':
        out.append(f"  mapping: dict with {len(v)} nodes")
    else:
        out.append(f"  {k}: {repr(v)[:150]}")

out.append("\n--- Mapping node structure ---")
for node_id, node in c['mapping'].items():
    msg = node.get('message')
    if msg and msg.get('author', {}).get('role') in ('user', 'assistant'):
        out.append(f"  Node keys: {list(node.keys())}")
        out.append(f"  Message keys: {list(msg.keys())}")
        out.append(f"  Author: {msg.get('author')}")
        content = msg.get('content', {})
        out.append(f"  Content keys: {list(content.keys())}")
        out.append(f"  Content type: {content.get('content_type')}")
        parts = content.get('parts', [])
        if parts and isinstance(parts[0], str):
            out.append(f"  First part (preview): {parts[0][:300]}")
        break

out.append("\n--- All conversation titles ---")
for c2 in data:
    ct = c2.get('create_time', 0)
    title = c2.get('title', '')
    if ct:
        dt = datetime.datetime.fromtimestamp(ct).strftime('%Y-%m-%d')
    else:
        dt = 'unknown'
    out.append(f"  [{dt}] {title}")

with open(r'c:\Users\rs280\OneDrive\Desktop\GPT-Json\analysis_output.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))

print("Done! Written to analysis_output.txt")
