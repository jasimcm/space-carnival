"""Write the workshop planner and cards into index.html from tools/workshops.json.

Usage (from the repo root):  python3 tools/workshops.py
Each workshop has day, start, end (24h "HH:MM"), name, kind, room, and optionally
"link" (its shareable event page) and "poster" (a path under assets/workshops/).
Without a link the card shows "Link soon" instead of a Register button.
"""
import html
import json
from datetime import date

START, END = '<!-- workshops:start -->', '<!-- workshops:end -->'
ROOMS = ['MakerSpace', 'Couch Corner', 'Conference Room', 'Event Hall', 'Car Parking']
e = html.escape


def mins(hm):
    h, m = map(int, hm.split(':'))
    return h * 60 + m


def t12(hm, suffix=True):
    h, m = map(int, hm.split(':'))
    s = 'am' if h < 12 or h == 24 else 'pm'
    h = h % 12 or 12
    return f'{h}{":%02d" % m if m else ""}{" " + s if suffix else ""}'


def span(w):
    return f'{t12(w["start"])} – {t12(w["end"])}'


def anchor(w):
    return 'ws-' + (w.get('link', '').rstrip('/').split('/')[-1].lower() or
                    ''.join(c for c in w['name'].lower() if c.isalnum()))


def overlaps(w, day):
    return [o for o in day if o is not w and mins(o['start']) < mins(w['end']) and mins(w['start']) < mins(o['end'])]


def planner(ws):
    """Rooms down the side, half-hour columns across; parallel workshops sit in the same columns."""
    first = min(mins(w['start']) for w in ws) // 60 * 60
    last = -(-max(mins(w['end']) for w in ws) // 60) * 60
    cols = (last - first) // 30
    rooms = [r for r in ROOMS if any(w['room'] == r for w in ws)] + \
            sorted({w['room'] for w in ws} - set(ROOMS))
    col = lambda hm: (mins(hm) - first) // 30 + 2   # column 1 holds the room names
    parts = ['<span class="tl-corner" aria-hidden="true"></span>']
    for h in range(first, last, 60):
        c = (h - first) // 30 + 2
        parts.append(f'<span class="tl-hour" style="grid-column:{c}/span 2">{t12(f"{h // 60:02d}:00")}</span>')
        parts.append(f'<i class="tl-line" style="grid-column:{c}" aria-hidden="true"></i>')
    for r, room in enumerate(rooms, start=2):
        parts.append(f'<span class="tl-room" style="grid-row:{r}">{e(room)}</span>')
        parts.append(f'<i class="tl-lane" style="grid-row:{r}" aria-hidden="true"></i>')
    for w in ws:
        r = rooms.index(w['room']) + 2
        parts.append(
            f'<a class="tl-item" href="#{anchor(w)}" style="grid-row:{r};grid-column:{col(w["start"])}/{col(w["end"])}">'
            f'<b>{e(w["name"])}</b><small>{t12(w["start"], False)}–{t12(w["end"])}</small></a>')
    body = '\n            '.join(parts)
    return f'''        <div class="tl" role="region" aria-label="Workshop timeline by room" tabindex="0">
          <div class="tl-grid" style="--cols:{cols};--rows:{len(rooms)}">
            {body}
          </div>
        </div>'''


SHORT = {'Conference Room': 'Conf. Room'}
BREAKS = {'Narrative': 'Narra|tive', 'Signature': 'Signa|ture', 'Balloonary': 'Balloon|ary', 'Charmify': 'Charm|ify',
          'Projection': 'Projec|tion', 'Becoming': 'Becom|ing', '#JustWokeUpLikeThis': '#Just|Woke|Up|Like|This',
          'Typography': 'Typo|graphy', 'Painting': 'Paint|ing'}


def soft(name):
    """Escape a name and add soft hyphens to long words so narrow timetable columns break them cleanly."""
    out = []
    for word in name.split(' '):
        w = BREAKS.get(word)
        if w is None and len(word) > 8:
            w = word[:len(word) // 2] + '|' + word[len(word) // 2:]
        out.append('&shy;'.join(e(part) for part in (w or word).split('|')))
    return ' '.join(out)


def planner_v(ws):
    """For narrower screens: rooms across the top, time running down, so workshops on at
    the same time share a row. Stretches of time with nothing on fold into one short row."""
    first = min(mins(w['start']) for w in ws) // 60 * 60
    last = -(-max(mins(w['end']) for w in ws) // 30) * 30
    rooms = [r for r in ROOMS if any(w['room'] == r for w in ws)] + \
            sorted({w['room'] for w in ws} - set(ROOMS))
    slots = list(range(first, last, 30))
    busy = [any(mins(w['start']) <= t < mins(w['end']) for w in ws) for t in slots]
    row_of, rows, r, i = {}, [], 2, 0          # row 1 holds the room names
    while i < len(slots):
        if busy[i]:
            row_of[slots[i]] = r; rows.append(('slot', slots[i], r)); r += 1; i += 1
        else:
            j = i
            while j < len(slots) and not busy[j]:
                row_of[slots[j]] = r; j += 1
            rows.append(('gap', slots[i], r, slots[j] if j < len(slots) else last)); r += 1; i = j
    row_of[last] = r
    hm = lambda m: f'{m // 60:02d}:{m % 60:02d}'
    parts = ['<span class="tv-corner" aria-hidden="true"></span>']
    for c, room in enumerate(rooms, start=2):
        parts.append(f'<span class="tv-room" style="grid-column:{c}">{e(SHORT.get(room, room))}</span>')
    for row in rows:
        if row[0] == 'slot':
            _, t, rr = row
            if t % 60 == 0:
                parts.append(f'<span class="tv-hour" style="grid-row:{rr}">{t12(hm(t))}</span>')
                parts.append(f'<i class="tv-line" style="grid-row:{rr}" aria-hidden="true"></i>')
        else:
            _, t, rr, t2 = row
            parts.append(f'<span class="tv-gap" style="grid-row:{rr}">{t12(hm(t), False)}–{t12(hm(t2))} · nothing scheduled</span>')
    for w in ws:
        c = rooms.index(w['room']) + 2
        parts.append(
            f'<a class="tv-item" href="#{anchor(w)}" style="grid-column:{c};grid-row:{row_of[mins(w["start"])]}/{row_of[mins(w["end"])] if mins(w["end"]) in row_of else row_of[mins(w["end"]) - 30] + 1}">'
            f'<b>{soft(w["name"])}</b><small>{t12(w["start"], False)}–{t12(w["end"])}</small></a>')
    body = '\n            '.join(parts)
    return f'''        <div class="tv" role="region" aria-label="Workshop timetable by room">
          <div class="tv-grid" style="--rooms:{len(rooms)};--rows:{r - 2}">
            {body}
          </div>
        </div>'''


def card(w, day):
    poster = (f'<img src="{e(w["poster"])}" alt="Poster for {e(w["name"])}" loading="lazy" width="600" height="338">'
              if w.get('poster') else '')
    go = (f'<a class="ws-go" href="{e(w["link"])}" target="_blank" rel="noopener">Register <span aria-hidden="true">↗</span></a>'
          if w.get('link') else '<span class="ws-go ws-soon">Link soon</span>')
    others = overlaps(w, day)
    clash = (f'<p class="ws-clash"><b>Same time as</b> {e(", ".join(o["name"] for o in others))}</p>'
             if others else '<p class="ws-clash ws-free">Nothing else on at this time</p>')
    return f'''          <article class="ws-card" id="{anchor(w)}">
            {poster}<div class="ws-body">
              <time datetime="{w["day"]}T{w["start"]}">{span(w)}</time>
              <h4>{e(w["name"])}</h4>
              <p class="ws-kind">{e(w["kind"])}</p>
              <p class="ws-room">{e(w["room"])}</p>
              {clash}
              {go}
            </div>
          </article>'''


def build(items):
    days = {}
    for w in items:
        days.setdefault(w['day'], []).append(w)
    out = []
    for d, ws in sorted(days.items()):
        ws.sort(key=lambda w: (mins(w['start']), ROOMS.index(w['room']) if w['room'] in ROOMS else 99))
        label = date.fromisoformat(d).strftime('%a · %-d %b')
        n = len(ws)
        cards = '\n'.join(card(w, ws) for w in ws)
        out.append(f'''      <div class="ws-day">
        <h3>{label} <small>{n} workshop{"s" if n != 1 else ""}</small></h3>
{planner(ws) + chr(10) + planner_v(ws) if n > 1 else ""}
        <div class="ws-grid">
{cards}
        </div>
      </div>''')
    return '\n'.join(out)


items = json.load(open('tools/workshops.json'))
page = open('index.html').read()
a, b = page.index(START) + len(START), page.index(END)
page = page[:a] + '\n' + build(items) + '\n      ' + page[b:]
open('index.html', 'w').write(page)
print(f'{len(items)} workshops written, {sum(1 for w in items if w.get("link"))} with links')
