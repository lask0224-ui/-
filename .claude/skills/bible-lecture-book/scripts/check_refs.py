"""인용 바로 뒤에 적은 장절이 그 인용의 본문과 맞는지 확인한다.

usage: python3 check_refs.py <본문 txt 폴더> <원고.md> --book 삿:1-7,룻:8-10
       (강 전체가 한 책이면 --book 수)
- “…”(6:12), “…”(신 7:25–26) 꼴만 본다. 책 이름이 없으면 --book의 강 범위로 정한다.
- 인용이 적힌 구절에 없으면 가장 비슷한 구절을 후보로 보여 준다. 고칠지는 사람이 본문을 보고 정한다.
"""
import argparse
import difflib
import glob
import os
import re

QUOTE = re.compile(r"“([^”]+)”[.,]?\**\s*\((?:([가-힣]{1,2}) ?)?(\d+):(\d+)[ab]?(?:[–\-~](?:(\d+):)?(\d+)[ab]?)?")


def norm(s):
    return re.sub(r"[^가-힣0-9]", "", s)


def ratio(q, text):
    """인용 q 가운데 본문에 이어서 나오는 글자의 비율"""
    sm = difflib.SequenceMatcher(None, q, text, autojunk=False)
    return sum(b.size for b in sm.get_matching_blocks() if b.size >= 2) / max(len(q), 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bible")
    ap.add_argument("md")
    ap.add_argument("--book", required=True)
    a = ap.parse_args()
    verses, order = {}, []
    for f in sorted(glob.glob(os.path.join(a.bible, "*.txt"))):
        for line in open(f, encoding="utf-8"):
            m = re.match(r"(\D+)(\d+):(\d+)\s+(.*)", line.strip())
            if m:
                k = (m.group(1), int(m.group(2)), int(m.group(3)))
                verses[k] = norm(re.sub(r"<[^>]*>", "", m.group(4)))
                order.append(k)
    if not verses:
        raise SystemExit("본문을 읽지 못함: " + a.bible)
    books = {k[0] for k in verses}
    ranges = []
    for part in a.book.split(","):
        b, _, r = part.partition(":")
        lo, _, hi = r.partition("-")
        ranges.append((b, int(lo or 0), int(hi or lo or 999)))
    lecture, seen, bad, missing = 0, 0, 0, set()
    for ln, line in enumerate(open(a.md, encoding="utf-8"), 1):
        h = re.match(r"## (\d+)(?:강|\.)", line)
        if h:
            lecture = int(h.group(1))
        for m in QUOTE.finditer(line):
            book = m.group(2) or next((b for b, lo, hi in ranges if lo <= lecture <= hi), ranges[0][0])
            if book not in books:
                missing.add(book)
                continue
            c, v = int(m.group(3)), int(m.group(4))
            c2, v2 = int(m.group(5) or c), int(m.group(6) or v)
            q = norm(m.group(1))
            if len(q) < 4:
                continue
            seen += 1
            here = "".join(verses[k] for k in order if k[0] == book and (c, v) <= k[1:] <= (c2, v2))
            r = ratio(q, here)
            if r >= 0.8:
                continue
            bad += 1
            best = max((k for k in order if k[0] == book), key=lambda k: ratio(q, verses[k]))
            why = "없는 구절" if not here else f"일치 {r:.0%}"
            print(f"{ln}행 {book} {m.group(3)}:{m.group(4)} [{why}] “{m.group(1)[:40]}” → 후보 {best[0]} {best[1]}:{best[2]} ({ratio(q, verses[best]):.0%})")
    print(f"장절이 붙은 인용 {seen}곳 확인, 살펴볼 곳 {bad}")
    if missing:
        print("본문이 없어 확인하지 못한 책:", " ".join(sorted(missing)))


if __name__ == "__main__":
    main()
