"""Write the workshop schedule into index.html from tools/workshops.json.

Usage (from the repo root):  python3 tools/workshops.py
Each workshop can have "link" (its shareable event page) and "poster" (a path under assets/workshops/).
Without a link the card shows "Link soon" instead of a Register button.
"""
import html
import json
from datetime import date

START, END = '<!-- workshops:start -->', '<!-- workshops:end -->'


def t12(hm):
    h, m = map(int, hm.split(':'))
    suffix = 'am' if h < 12 else 'pm'
    h = h % 12 or 12
    return f'{h}{":%02d" % m if m else ""} {suffix}'


def card(w):
    e = html.escape
    poster = (f'<img src="{e(w["poster"])}" alt="Poster for {e(w["name"])}" loading="lazy" width="600" height="338">'
              if w.get('poster') else '')
    go = (f'<a class="ws-go" href="{e(w["link"])}" target="_blank" rel="noopener">Register <span aria-hidden="true">↗</span></a>'
          if w.get('link') else '<span class="ws-go ws-soon">Link soon</span>')
    return f'''        <article class="ws-card{" has-poster" if poster else ""}">
          {poster}<div class="ws-body">
            <time datetime="{w["day"]}T{w["start"]}">{t12(w["start"])} – {t12(w["end"])}</time>
            <h4>{e(w["name"])}</h4>
            <p>{e(w["kind"])}</p>
            {go}
          </div>
        </article>'''


def build(items):
    days = {}
    for w in items:
        days.setdefault(w['day'], []).append(w)
    out = []
    for d, ws in sorted(days.items()):
        label = date.fromisoformat(d).strftime('%a · %-d %b')
        ws.sort(key=lambda w: w['start'])
        out.append(f'''      <div class="ws-day">
        <h3>{label} <small>{len(ws)} workshop{"s" if len(ws) != 1 else ""}</small></h3>
        <div class="ws-grid">
{chr(10).join(card(w) for w in ws)}
        </div>
      </div>''')
    return '\n'.join(out)


items = json.load(open('tools/workshops.json'))
page = open('index.html').read()
a, b = page.index(START) + len(START), page.index(END)
page = page[:a] + '\n' + build(items) + '\n      ' + page[b:]
open('index.html', 'w').write(page)
print(f'{len(items)} workshops written, {sum(1 for w in items if w.get("link"))} with links')
