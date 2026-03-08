"""
kindle.py — KindleRecap CLI
Usage:
  python3 kindle.py list
  python3 kindle.py highlights "Book Title"
  python3 kindle.py context "Book Title" "Author Name"
"""
import sys
import re
import os
import json
import urllib.request
import urllib.parse
from collections import defaultdict
from datetime import datetime

CLIPPINGS_PATH = os.path.expanduser('~/kindle/clippings.txt')


def read_clippings():
    if not os.path.exists(CLIPPINGS_PATH):
        print("ERROR: Clippings file not found at ~/kindle/clippings.txt")
        sys.exit(1)
    with open(CLIPPINGS_PATH, 'r', encoding='utf-8-sig') as f:
        return f.read()


def parse_entries(content):
    """Parse clippings content into (title, meta_line, text_lines) tuples."""
    entries = []
    for entry in content.split('=========='):
        lines = [l.strip() for l in entry.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        title = lines[0].lstrip('\ufeff')
        if not re.match(r'^.+\(.+\)\s*$', title):
            continue
        meta = next((l for l in lines if l.startswith('- Your')), None)
        if not meta:
            continue
        text = [l for l in lines if not l.startswith('- Your') and l != title]
        entries.append((title, meta, text))
    return entries


def cmd_list():
    entries = parse_entries(read_clippings())
    date_pattern = re.compile(r'Added on \w+, (\w+ \d+, \d+ \d+:\d+:\d+ [AP]M)')
    books = defaultdict(lambda: {'count': 0, 'last_date': None})

    for title, meta, _ in entries:
        books[title]['count'] += 1
        m = date_pattern.search(meta)
        if m:
            try:
                date = datetime.strptime(m.group(1), '%B %d, %Y %I:%M:%S %p')
                if books[title]['last_date'] is None or date > books[title]['last_date']:
                    books[title]['last_date'] = date
            except ValueError:
                pass

    sorted_books = sorted(books.items(), key=lambda x: x[1]['last_date'] or datetime.min, reverse=True)
    for i, (title, info) in enumerate(sorted_books, 1):
        date_str = info['last_date'].strftime('%b %d, %Y') if info['last_date'] else 'unknown'
        print(f"{i:2}. {title} — {info['count']} highlights, last: {date_str}")


def cmd_highlights(title_match):
    entries = parse_entries(read_clippings())
    highlights = [
        '\n'.join(text)
        for title, _, text in entries
        if title_match.lower() in title.lower() and text
    ]
    out_path = '/tmp/kindle-highlights.txt'
    with open(out_path, 'w') as f:
        for i, h in enumerate(highlights, 1):
            f.write(f"[{i}] {h}\n\n")
    print(f"{len(highlights)} highlights written to {out_path}")


def fetch_json(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'KindleRecap/1.0'})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def cmd_context(title, author):
    output = []

    # Wikipedia
    search_url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": title, "srlimit": 1, "format": "json"
    })
    wiki_text = None
    data = fetch_json(search_url)
    if data:
        results = data.get("query", {}).get("search", [])
        if results:
            slug = results[0]["title"].replace(" ", "_")
            summary = fetch_json(f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(slug)}")
            if summary:
                wiki_text = summary.get("extract")
    output.append(f"WIKIPEDIA\n{wiki_text}" if wiki_text else "WIKIPEDIA\n(no result)")

    # Open Library
    ol_url = "https://openlibrary.org/search.json?" + urllib.parse.urlencode({
        "title": title, "author": author, "limit": 1
    })
    ol_lines = []
    data = fetch_json(ol_url)
    if data:
        docs = data.get("docs", [])
        if docs:
            doc = docs[0]
            if doc.get("first_publish_year"):
                ol_lines.append(f"First published: {doc['first_publish_year']}")
            if doc.get("edition_count"):
                ol_lines.append(f"Editions: {doc['edition_count']}")
            subjects = doc.get("subject", [])[:5]
            if subjects:
                ol_lines.append(f"Subjects: {', '.join(subjects)}")
    output.append("OPEN LIBRARY\n" + "\n".join(ol_lines) if ol_lines else "OPEN LIBRARY\n(no result)")

    with open("/tmp/kindle-context.txt", "w") as f:
        f.write("\n\n".join(output) + "\n")


USAGE = """Usage:
  python3 kindle.py list
  python3 kindle.py highlights "Book Title"
  python3 kindle.py context "Book Title" "Author Name"
"""

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "list":
        cmd_list()
    elif cmd == "highlights":
        if len(sys.argv) < 3:
            print('Usage: python3 kindle.py highlights "Book Title"')
            sys.exit(1)
        cmd_highlights(sys.argv[2])
    elif cmd == "context":
        if len(sys.argv) < 4:
            print('Usage: python3 kindle.py context "Book Title" "Author Name"')
            sys.exit(1)
        cmd_context(sys.argv[2], sys.argv[3])
    else:
        print(f"Unknown command: {cmd}\n{USAGE}")
        sys.exit(1)
