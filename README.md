# Rail Finder Columbus

Concerts, theater and film within 40 miles of downtown Columbus, rated by front-row odds.

Page: https://jseemann.github.io/rail/
Feed: https://jseemann.github.io/rail/rail-finder-columbus.ics

- `index.html`: the page (loads `events.json` from the same folder)
- `events.json`: listings data
- `make_ics.py`: builds the calendar feed
- `jambase.py`: lists every JamBase show near Columbus and what `events.json` is missing

Rebuild feed: `python3 make_ics.py events.json rail-finder-columbus.ics`
