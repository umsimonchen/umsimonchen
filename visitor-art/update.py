"""Rebuild a public gallery from validated GitHub Issues; standard library only."""
import html
import json
import os
import re
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

COLORS = ['#ffffff','#101820','#26364b','#68788c','#b8c2d1','#e63946','#f98646','#f9c66d','#f5e663','#78c850','#2ba66b','#35c7c9','#3498db','#5555ae','#ad65d4','#f58fbd']
TITLE = '[Visitor Art] New drawing'
ROOT = Path(__file__).resolve().parent


def collect(issues):
    records, limits = [], Counter()
    for issue in sorted(issues, key=lambda i: (i['created_at'], i['number'])):
        if 'pull_request' in issue or issue.get('title') != TITLE:
            continue
        if any(label['name'] == 'visitor-art-hidden' for label in issue.get('labels', [])):
            continue
        body = (issue.get('body') or '').replace('\r\n', '\n').strip()
        match = re.fullmatch(r'ARTWORK_V1\n([0-9a-f]{1024})', body)
        if not match or set(match[1]) == {'0'}:
            continue
        author = issue['user']['login']
        date = issue['created_at']
        key = (author, date[:10])
        if limits[key] >= 3:
            continue
        limits[key] += 1
        records.append({'issue': issue['number'], 'author': author, 'date': date, 'pixels': match[1]})
    return list(reversed(records))


def gallery_svg(records):
    rows = min(3, (len(records) + 3) // 4)
    height = 116 + max(1, rows) * 148
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}">',
             f'<rect width="760" height="{height}" rx="16" fill="#10151e"/>',
             '<g font-family="system-ui,sans-serif" fill="#edf2fa">',
             '<text x="24" y="35" font-weight="bold" font-size="23">YOU WERE HERE.</text>',
             f'<text x="24" y="61" fill="#a6b5c9" font-size="14">{len(records)} artworks · {len({r["author"] for r in records})} artists · latest 12</text>']
    if not records:
        parts.append('<text x="380" y="155" text-anchor="middle" fill="#f9c66d" font-size="20">Be the first artist!</text>')
    for i, record in enumerate(records[:12]):
        x, y = 24 + i % 4 * 184, 82 + i // 4 * 148
        parts.append(f'<rect x="{x}" y="{y}" width="160" height="138" rx="8" fill="#1b2331"/>')
        parts.append(f'<g transform="translate({x+32} {y+8})" shape-rendering="crispEdges">')
        for j, digit in enumerate(record['pixels']):
            parts.append(f'<rect x="{j%32*3}" y="{j//32*3}" width="3" height="3" fill="{COLORS[int(digit,16)]}"/>')
        parts.append('</g>')
        author = html.escape('@' + record['author'][:20])
        parts.append(f'<text x="{x+80}" y="{y+122}" font-size="12" text-anchor="middle">{author}</text>')
    return ''.join(parts) + '</g></svg>\n'


def fetch_issues():
    repo, token = os.environ['GITHUB_REPOSITORY'], os.environ['GH_TOKEN']
    page, issues = 1, []
    while True:
        url = f'https://api.github.com/repos/{repo}/issues?state=all&per_page=100&page={page}'
        req = Request(url, headers={'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json', 'User-Agent': 'visitor-art-gallery'})
        with urlopen(req, timeout=30) as response:
            batch = json.load(response)
        issues.extend(batch)
        if len(batch) < 100:
            return issues
        page += 1


if __name__ == '__main__':
    records = collect(fetch_issues())
    (ROOT / 'data.json').write_text(json.dumps(records, separators=(',', ':')) + '\n', encoding='utf-8')
    (ROOT / 'gallery.svg').write_text(gallery_svg(records), encoding='utf-8')
    print(f'Gallery rebuilt: {len(records)} valid artworks')
