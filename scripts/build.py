"""Redraws the profile from live GitHub data. Runs every night in GitHub Actions."""
import collections
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import draw

ROOT = Path(__file__).parent.parent
LIVE = ROOT / "assets" / "live"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
USER = CFG["user"]

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount } } } }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name url pushedAt isEmpty stargazerCount
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
        releases(first: 50, orderBy: {field: CREATED_AT, direction: DESC}) {
          nodes { tagName isDraft isPrerelease releaseAssets(first: 20) { nodes { name size downloadCount } } }
        }
      }
    }
  }
}"""


def github():
    """Public, non-fork repos of the user, and GitHub's own contribution calendar."""
    repos, after, calendar = [], None, {}
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": USER, "after": after}}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER})
        with urllib.request.urlopen(req, timeout=60) as r:
            answer = json.load(r)
        user = (answer.get("data") or {}).get("user") or {}
        if not user.get("repositories"):
            raise SystemExit(f"GitHub said: {answer.get('errors')}")
        for week in ((user.get("contributionsCollection") or {}).get("contributionCalendar") or {}).get("weeks", []):
            for day in week["contributionDays"]:
                calendar[dt.date.fromisoformat(day["date"])] = day["contributionCount"]
        page = user["repositories"]
        repos += [r for r in page["nodes"] if not r["isEmpty"]]
        if not page["pageInfo"]["hasNextPage"]:
            return repos, calendar
        after = page["pageInfo"]["endCursor"]


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def history(repos):
    """When every commit of mine was made. Read from git itself, so commits GitHub can't link to the account still count."""
    mine, zone, seen, when = set(CFG["commit_names"]), ZoneInfo(CFG["timezone"]), set(), []
    with tempfile.TemporaryDirectory() as tmp:
        for r in repos:
            path = f"{tmp}/{r['name']}.git"
            git("clone", "-q", "--bare", "--filter=blob:none", r["url"], path)
            for line in git("-C", path, "log", "--no-merges", "--format=%H%x09%at%x09%an").splitlines():
                sha, at, name = line.split("\t", 2)
                if name in mine and sha not in seen:
                    seen.add(sha)
                    when.append(dt.datetime.fromtimestamp(int(at), zone))
    return when


def streaks(days, today):
    """Current and longest run of days in a row. Today may still be empty."""
    longest = run = 0
    last = None
    for day in sorted(days):
        run = run + 1 if last and (day - last).days == 1 else 1
        longest, last = max(longest, run), day
    return (run if last and (today - last).days <= 1 else 0), longest


def languages(repos, today):
    """What the repos I touched in the last 12 months are made of."""
    size, since = collections.Counter(), (today - dt.timedelta(days=365)).isoformat()
    for r in repos:
        if r["pushedAt"] < since:
            continue
        for e in r["languages"]["edges"]:
            if e["node"]["name"] not in CFG["hide_languages"]:
                size[e["node"]["name"]] += e["size"]
    total = sum(size.values()) or 1
    return [(n, s / total * 100) for n, s in size.most_common(5)]


def releases(repo):
    return [r for r in repo["releases"]["nodes"] if not r["isDraft"] and not r["isPrerelease"]]


def summary(repos, calendar, commits, today):
    year = lambda days: {d: n for d, n in days.items() if 0 <= (today - d).days < 365 and n}
    mine = collections.Counter(c.date() for c in commits)
    a, b = year(mine), year(calendar)
    noun, days, every = ("commits", a, mine) if sum(a.values()) >= sum(b.values()) else ("contributions", b, b)
    now, longest = streaks([d for d, n in every.items() if n], today)
    stars = sum(r["stargazerCount"] for r in repos)
    downloads = sum(x["downloadCount"] for r in repos for rel in r["releases"]["nodes"] for x in rel["releaseAssets"]["nodes"])
    show, s = CFG["show_card_from"], lambda n: "" if n == 1 else "s"
    stats = []  # the first three that are worth showing
    if now >= show["streak"]:
        stats.append(("Streak", str(now), "days in a row"))
    if stars >= show["stars"]:
        stats.append(("Stars", f"{stars:,}", "on my repos"))
    if downloads >= show["downloads"]:
        stats.append(("Downloads", f"{downloads:,}", "of my apps"))
    stats += [("Longest streak", str(longest), f"day{s(longest)} in a row"), ("Active days", str(len(days)), "this past year"), ("Original repos", str(len(repos)), "and counting")]
    hours = collections.Counter(c.hour for c in commits if (today - c.date()).days < 365)
    return dict(today=today, days=days, total=sum(days.values()), noun=noun, stats=stats[:3], languages=languages(repos, today),
                hours=[hours[h] for h in range(24)], place=CFG["timezone"].split("/")[-1].replace("_", " ").replace("Ho Chi Minh", "Vietnam"))


def blitzblitz(repos):
    """Size, tests and pictures of BlitzBlitz, straight from its own repo."""
    repo = next(r for r in repos if r["name"] == "BlitzBlitz")
    latest = releases(repo)[0]
    setup = max((a["size"] for a in latest["releaseAssets"]["nodes"] if a["name"].endswith("cai-dat.exe")), default=0)
    with tempfile.TemporaryDirectory() as tmp:
        git("clone", "-q", "--depth", "1", repo["url"], tmp)
        rust = [f.read_text(encoding="utf-8", errors="replace") for f in Path(tmp).rglob("*.rs") if "gen" not in f.relative_to(tmp).parts]
        pictures(Path(tmp) / "docs" / "anh")
    lines = sum(t.count("\n") for t in rust)
    tests = sum(len(re.findall(r"#\[(?:tokio::)?test\]", t)) for t in rust)
    return {"bb_version": latest["tagName"].lstrip("v"), "bb_size": f"{setup / 1e6:.0f} MB", "bb_lines": f"{lines // 1000 * 1000:,}", "bb_tests": f"{tests // 100 * 100:,}"}


def pictures(source):
    """Copies the BlitzBlitz pictures when they change. Keeps the old ones if a file was renamed."""
    note = LIVE / "sources.json"
    known = json.loads(note.read_text()) if note.exists() else {}
    for name, target in {"cover.png": "blitzblitz.webp", "note-to-task.webp": "blitzblitz-note-to-task.webp", "habit.webp": "blitzblitz-habit.webp"}.items():
        file = source / name
        if not file.exists():
            continue
        mark = hashlib.sha256(file.read_bytes()).hexdigest()[:16]
        if known.get(name) == mark and (LIVE / target).exists():
            continue
        if name.endswith(".png"):
            from PIL import Image, ImageDraw
            im = Image.open(file).convert("RGB")
            mask = Image.new("L", (im.width * 2, im.height * 2))
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), im.width // 21, fill=255)
            im.putalpha(mask.resize(im.size, Image.LANCZOS))
            im.save(LIVE / target, quality=92, method=6)
        else:
            (LIVE / target).write_bytes(file.read_bytes())
        known[name] = mark
    note.write_text(json.dumps(known, indent=1) + "\n")


def recent(repos):
    rows = ["| Last push | Project | Latest release |", "|---|---|---|"]
    skip = {n.lower() for n in CFG["skip_repos"]}
    for r in [r for r in repos if r["name"].lower() not in skip][:5]:
        day = dt.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00")).astimezone(ZoneInfo(CFG["timezone"]))
        out = releases(r)
        rows.append(f'| {day.day}&nbsp;{day:%b}&nbsp;{day:%Y} | **[{r["name"]}]({r["url"]})** | ' + (f'[{out[0]["tagName"]}]({r["url"]}/releases/latest)' if out else "") + " |")
    return "\n".join(rows)


def main():
    LIVE.mkdir(parents=True, exist_ok=True)
    today = dt.datetime.now(ZoneInfo(CFG["timezone"])).date()
    repos, calendar = github()
    data = summary(repos, calendar, history(repos), today)
    files = {"habits.svg": draw.habits(data, False), "habits-mobile.svg": draw.habits(data, True)}
    for theme in ("light", "dark"):
        for mobile, end in ((False, ""), (True, "-mobile")):
            files[f"hero-{theme}{end}.svg"] = draw.hero(CFG, theme, mobile)
            files[f"activity-{theme}{end}.svg"] = draw.activity(data, theme, mobile)
            files[f"footer-{theme}{end}.svg"] = draw.footer(theme, mobile)
    for label, name in (("Social Studio", "studio"), ("Word of the Day", "word"), ("KOReader patch", "koreader"), ("PPTX Translator", "pptx")):
        files[f"card-{name}.svg"] = draw.small(label)
    for name, content in files.items():
        (LIVE / name).write_text(content, encoding="utf-8")
    words = {"recent": recent(repos), "updated": f"{today.day} {today:%b %Y}", **blitzblitz(repos)}
    page = (ROOT / "README.template.md").read_text(encoding="utf-8")
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: words[m[1]], page)
    (ROOT / "README.md").write_text(page, encoding="utf-8")
    print(f'{data["total"]} {data["noun"]}, {len(repos)} repos, BlitzBlitz {words["bb_version"]}')


if __name__ == "__main__":
    main()
