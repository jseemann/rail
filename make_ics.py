import json, hashlib, datetime, sys

TIER = {"bar": "5/5 Walk-up rail", "listening": "4/5 Grab the front table", "club": "4/5 Doors-early rail",
        "stage": "4/5 Pick row A", "hall": "3/5 Line up for it", "theater": "2/5 Win the on-sale", "arena": "1/5 Hard mode"}

def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def fold(line):
    out, b = [], line.encode()
    while len(b) > 74:
        cut = 74
        while (b[cut] & 0xC0) == 0x80:
            cut -= 1
        out.append(b[:cut].decode()); b = b" " + b[cut:]
    out.append(b.decode())
    return "\r\n".join(out)

def build(data, today):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Rail Finder Columbus//EN", "CALSCALE:GREGORIAN",
         "METHOD:PUBLISH", "X-WR-CALNAME:Rail Finder Columbus", "X-WR-TIMEZONE:America/New_York",
         "X-PUBLISHED-TTL:PT12H", "REFRESH-INTERVAL;VALUE=DURATION:PT12H"]
    for e in data["events"]:
        end = e.get("e", e["d"])
        if end < today:
            continue
        v = data["venues"][e["v"]]
        d0 = e["d"].replace("-", "")
        d1 = (datetime.date.fromisoformat(end) + datetime.timedelta(days=1)).strftime("%Y%m%d")
        uid = hashlib.sha1(f'{e["d"]}|{e["a"]}|{e["v"]}'.encode()).hexdigest()[:20] + "@railfinder"
        desc = []
        if e["s"]:
            desc.append(("" if e["c"] == "theater" else "with ") + e["s"])
        desc.append(f'{v["name"]} ({v["area"]}, {v["cap"]:,} cap)')
        if e.get("big"):
            desc.append("Big act, small room")
        if e.get("p"):
            desc.append("Draw: " + ["", "Local", "Up-and-coming", "Established", "Big name", "Star"][e["p"]])
        desc.append("Front-row odds: " + TIER[v["tier"]])
        if "e" in e:
            desc.append("Runs through " + end)
        desc.append("Check doors and showtime: " + v["url"])
        L += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}",
              f"DTSTART;VALUE=DATE:{d0}", f"DTEND;VALUE=DATE:{d1}",
              fold("SUMMARY:" + esc(("★ " if e.get("big") else "") + e["a"] + (f' ({e["g"]})' if e.get("g") and e["g"] != "Genre unconfirmed" else "") + " @ " + v["name"])),
              fold("LOCATION:" + esc(v["name"] + ", " + v["area"] + ", OH")),
              fold("DESCRIPTION:" + esc("\n".join(desc))),
              fold("URL:" + v["url"]),
              "TRANSP:TRANSPARENT", "END:VEVENT"]
    L.append("END:VCALENDAR")
    return "\r\n".join(L) + "\r\n"

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    data = json.load(open(src))
    open(out, "w", newline="").write(build(data, datetime.date.today().isoformat()))
