import os, json, urllib.request
import matplotlib.pyplot as plt
import requests

USER = "Informaldehyde-xd"
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
HEADERS = {"User-Agent": "gh-dl-discord"}
if os.getenv("GITHUB_TOKEN"):
    HEADERS["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

def get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

# Fetch all repos & release download counts
repos, page = [], 1
while True:
    batch = get_json(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
    if not batch:
        break
    repos.extend(batch)
    page += 1

rows, grand_total = [], 0
for repo in repos:
    name = repo["name"]
    rel_page, total = 1, 0
    while True:
        rels = get_json(f"https://api.github.com/repos/{USER}/{name}/releases?per_page=100&page={rel_page}")
        if not rels:
            break
        for rel in rels:
            total += sum(a.get("download_count", 0) for a in rel.get("assets", []))
        rel_page += 1
    if total > 0:
        rows.append((total, name))
        grand_total += total

rows.sort(reverse=True)
top = rows[:15]  # Top 15 repos only

# Generate larger dark-mode PNG chart
fig, ax = plt.subplots(figsize=(13, 9), facecolor="#2b2d31")
ax.set_facecolor("#2b2d31")

names = [n for _, n in reversed(top)]
counts = [c for c, _ in reversed(top)]
bars = ax.barh(names, counts, color="#5865F2", height=0.68)

max_count = max(counts) if counts else 1
ax.set_xlim(0, max_count * 1.18)

for bar, c in zip(bars, counts):
    ax.text(
        bar.get_width() + max_count * 0.015,
        bar.get_y() + bar.get_height() / 2,
        f"{c:,}",
        va="center",
        color="#ffffff",
        fontsize=11,
        fontweight="bold",
    )

ax.set_title(
    f"{USER} — Total Release Downloads: {grand_total:,} (Top {len(top)})",
    color="#ffffff",
    fontsize=15,
    fontweight="bold",
    pad=16,
)
ax.tick_params(colors="#dbdee1", labelsize=11)
for spine in ["top", "right", "bottom"]:
    ax.spines[spine].set_visible(False)
ax.spines["left"].set_color("#4e5058")
ax.xaxis.set_visible(False)

plt.tight_layout()
plt.savefig("chart.png", dpi=200, facecolor="#2b2d31", bbox_inches="tight", pad_inches=0.35)

# Post embed + image to Discord using multipart/form-data
summary = "\n".join(f"**{n}** — `{c:,}`" for c, n in top) or "No release downloads yet."
summary = summary[:4000]  # Discord embed description max is 4096 chars

payload = {
    "embeds": [{
        "title": f"GitHub Downloads — {grand_total:,} total"[:256],
        "description": summary,
        "color": 5793266,
        "image": {"url": "attachment://chart.png"},
        "footer": {"text": f"Top {len(top)} repos • Updated automatically for {USER}"[:2048]}
    }]
}

webhook_url = WEBHOOK_URL.strip()
with open("chart.png", "rb") as f:
    resp = requests.post(
        webhook_url,
        data={"payload_json": json.dumps(payload)},
        files={"file": ("chart.png", f, "image/png")},
        timeout=20
    )

if not resp.ok:
    print("Discord error response:", resp.status_code, resp.text)
resp.raise_for_status()
