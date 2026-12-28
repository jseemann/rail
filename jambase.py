"""List every JamBase show within 60 miles of Columbus, one date window at a time.

Usage: python3 jambase.py out.json [--missing events.json]

JamBase's finder page only includes the first 40 results; the rest load on scroll.
Its own search form accepts date-first/date-last (YYYYMMDD), so this asks for short
windows and splits any window that has more shows than the page returned. Each
window's count is checked against the total JamBase prints. Exit code 1 = incomplete.
--missing also prints shows whose date + act are not in events.json (before any
genre or distance rules are applied).
"""
import datetime as dt, html, json, re, subprocess, sys, time

URL = ("https://www.jambase.com/concerts/finder?location=Columbus%2C%20OH%2C%20USA"
       "&lat=39.9909&lng=-83.0319&radius=60&date-preset=&date-first={:%Y%m%d}&date-last={:%Y%m%d}")
LINK = r'https://www\.jambase\.com/(?:show|festival)/[a-z0-9%-]+'


def fetch(a, b):
    for attempt in range(3):
        time.sleep(1 + 3 * attempt)
        page = subprocess.run(["curl", "-sL", "-m", "20", URL.format(a, b)],
                              capture_output=True, text=True).stdout
        m = re.search(r'results-count">\s*([\d,]+)', page)
        if m:
            return int(m[1].replace(",", "")), parse(page)
    return None, {}


def parse(page):
    found = {}
    # Every result is a list item, even festivals that have no structured data.
    for li in re.split(r'<li class="jbshow', page)[1:]:
        u, d = re.search(LINK, li), re.search(r'data-date="(\d{8})"', li)
        t = re.search(r'data-show-tracking-title="([^"]*)"', li)
        if u and d:
            s = d[1]
            found[u[0]] = {"d": f"{s[:4]}-{s[4:6]}-{s[6:]}", "acts": [], "venue": "", "city": "",
                           "title": html.unescape(t[1]) if t else "", "url": u[0]}
    for block in re.findall(r'(?s)<script[^>]*ld\+json[^>]*>(.*?)</script>', page):
        try:
            data = json.loads(block, strict=False)
        except ValueError:
            continue
        for e in data if isinstance(data, list) else [data]:
            url = (e.get("url") or "").rstrip("/")
            if not re.fullmatch(LINK, url):
                continue
            loc = e.get("location") or {}
            addr = loc.get("address")
            row = found.setdefault(url, {"url": url, "title": html.unescape(e.get("name", ""))})
            row.update(d=e.get("startDate", "")[:10], venue=html.unescape(loc.get("name", "")),
                       acts=[html.unescape(p.get("name", "")) for p in e.get("performer", [])],
                       city=addr.get("addressLocality", "") if isinstance(addr, dict) else "",
                       status=e.get("eventStatus", "").rsplit("/", 1)[-1])
            if e.get("endDate", "")[:10] > row["d"]:
                row["e"] = e["endDate"][:10]
    return found


def walk(a, b, shows, bad):
    total, found = fetch(a, b)
    if total is not None and total > len(found) and a < b:
        mid = a + (b - a) // 2
        walk(a, mid, shows, bad)
        walk(mid + dt.timedelta(1), b, shows, bad)
        return
    if total != len(found):
        bad.append(f"{a} to {b}: JamBase says {total}, read {len(found)}")
    shows.update(found)


def words(s):
    return set(re.findall(r"\w{2,}", s.lower())) - {"the", "and", "tribute", "of", "to", "at", "in", "band"}


def same_act(names, ours):
    """More than half the words of the shorter name match."""
    return 2 * len(names & ours) > min(len(names), len(ours))


def main():
    shows, bad, start = {}, [], dt.date.today()
    day, end = start, start + dt.timedelta(400)
    while day <= end:
        step = 13 if day < start + dt.timedelta(140) else 60
        walk(day, day + dt.timedelta(step), shows, bad)
        day += dt.timedelta(step + 1)
    rows = sorted(shows.values(), key=lambda r: (r["d"], r["url"]))
    with open(sys.argv[1], "w") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(len(rows), "shows found")
    if "--missing" in sys.argv:
        ours = json.load(open(sys.argv[sys.argv.index("--missing") + 1]))["events"]
        for r in rows:
            names = [words(n) for n in r["acts"][:1] + [r["title"].split(" - ")[0]] if words(n)]
            if not any(e["d"] <= r["d"] <= e.get("e", e["d"]) and
                       any(same_act(n, words(e["a"])) for n in names) for e in ours):
                print("MISSING", r["d"], "|", ", ".join(r["acts"][:6]) or r["title"], "|", r["venue"], "|", r["city"])
    for b in bad:
        print("INCOMPLETE", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
