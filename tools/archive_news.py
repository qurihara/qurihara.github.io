"""Move News items of one fiscal year from the top page into the News archive.

Usage:
    python3 tools/archive_news.py 2024          # dry run: list what would move
    python3 tools/archive_news.py 2024 --apply  # move them

A fiscal year N runs from N/4/1 to (N+1)/3/31, as in Japanese universities.
The item's date is the last YYYY/M/D (or "YYYY M/D") written in its text.

Both top-page fragments (site/home.fragment.html and site/index.fragment.html)
carry the same News list, so items are removed from both. The removed items are
written, newest first and grouped by fiscal year, to news-archive/news_archive.html
at the repository root. That folder is outside docs/, so it is kept in git but
not published on the site.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAGMENTS = ["site/home.fragment.html", "site/index.fragment.html"]
ARCHIVE = os.path.join(ROOT, "news-archive", "news_archive.html")
DATE = re.compile(r"(20\d\d)\s*/?\s*(\d{1,2})/(\d{1,2})")


def news_bounds(html):
    start = html.index("<ul>", html.index("News</h2>"))
    end = html.index("</ul>", start)
    return start + len("<ul>"), end


def item_date(item):
    text = re.sub(r"<[^>]+>", "", item)
    found = DATE.findall(text)
    if not found:
        return None
    y, m, d = (int(x) for x in found[-1])
    return (y, m, d)


def fiscal_year(date):
    y, m, _ = date
    return y if m >= 4 else y - 1


def split_items(body):
    return re.findall(r"<li>.*?</li>\n?", body, re.S)


def load_archive():
    """Return {fiscal_year: [item_html, ...]} from the archive file."""
    groups = {}
    if not os.path.exists(ARCHIVE):
        return groups
    html = open(ARCHIVE, encoding="utf-8").read()
    for m in re.finditer(r'<section data-fy="(\d+)">.*?<ul>\n(.*?)</ul>', html, re.S):
        groups[int(m.group(1))] = split_items(m.group(2))
    return groups


def write_archive(groups):
    os.makedirs(os.path.dirname(ARCHIVE), exist_ok=True)
    parts = [
        "<!DOCTYPE html>\n<html lang=\"ja\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>unryu.org News の保存版</title>\n</head>\n<body>\n"
        "<h1>unryu.org トップページの News（トップページから外した項目）</h1>\n"
        "<p>tools/archive_news.py が書き出す。新しい年度が上。"
        "トップページにいま載っている項目は site/home.fragment.html にある。</p>\n"
    ]
    for fy in sorted(groups, reverse=True):
        items = sorted(groups[fy], key=lambda it: item_date(it) or (0, 0, 0), reverse=True)
        parts.append(f'<section data-fy="{fy}">\n<h2>{fy}年度</h2>\n<ul>\n')
        parts.extend(it if it.endswith("\n") else it + "\n" for it in items)
        parts.append("</ul>\n</section>\n")
    parts.append("</body>\n</html>\n")
    open(ARCHIVE, "w", encoding="utf-8").write("".join(parts))


def main():
    fy = int(sys.argv[1])
    apply = "--apply" in sys.argv
    moved = None
    for rel in FRAGMENTS:
        path = os.path.join(ROOT, rel)
        html = open(path, encoding="utf-8").read()
        s, e = news_bounds(html)
        items = split_items(html[s:e])
        take = [it for it in items if item_date(it) and fiscal_year(item_date(it)) == fy]
        if moved is None:
            moved = take
        elif [re.sub(r"\s+", " ", x) for x in take] != [re.sub(r"\s+", " ", x) for x in moved]:
            sys.exit(f"{rel} の News が {FRAGMENTS[0]} と食い違う。止める。")
        if apply:
            body = html[s:e]
            for it in take:
                body = body.replace(it, "", 1)
            open(path, "w", encoding="utf-8").write(html[:s] + body + html[e:])
    for it in moved:
        print(item_date(it), re.sub(r"<[^>]+>", "", it).strip()[:60])
    print(f"{fy}年度の項目: {len(moved)} 件" + ("（移した）" if apply else "（試しに数えただけ）"))
    if apply and moved:
        groups = load_archive()
        have = {re.sub(r"\s+", " ", x) for x in groups.get(fy, [])}
        groups.setdefault(fy, []).extend(x for x in moved if re.sub(r"\s+", " ", x) not in have)
        write_archive(groups)
        print("保存先:", ARCHIVE)


if __name__ == "__main__":
    main()
