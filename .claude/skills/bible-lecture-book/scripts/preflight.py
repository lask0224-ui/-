"""PDF를 만들기 전에 원고와 작업 파일을 검사한다. 막는 문제가 있으면 1로 끝난다.

usage: python3 preflight.py <원고.md> --work <작업 폴더> --names <이름 파일> [--allow 요셉,한나]
- --names: 수강생 이름을 한 줄에 하나씩 적은 파일. 저장소 밖에 둔다. 전사본이 없던 책은 --no-names.
- --allow: 성경 인물과 이름이 같아, 나온 자리를 모두 확인한 이름
"""
import argparse
import glob
import os
import re
import subprocess

STATES = {"승인", "원문 유지", "보고"}


def rows(path, column):
    """표에서 (행 번호, 첫 칸, column 칸)을 낸다."""
    idx = None
    for ln, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.startswith("|"):
            idx = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if idx is None:
            idx = cells.index(column) if column in cells else -1
        elif idx >= 0 and not re.fullmatch(r"[-: ]*", "".join(cells)):
            yield ln, cells[0], cells[idx] if idx < len(cells) else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--work", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--names")
    g.add_argument("--no-names", action="store_true")
    ap.add_argument("--allow", default="")
    a = ap.parse_args()
    bad = []
    text = open(a.md, encoding="utf-8").read()

    for name, column in (("변경목록.md", "상태"), ("대조표.md", "반영")):
        path = os.path.join(a.work, name)
        if not os.path.exists(path):
            if name == "변경목록.md" or not a.no_names:
                bad.append(f"{name}가 없음")
            continue
        found = list(rows(path, column))
        if not found and name == "대조표.md":
            bad.append(f"{name}에 ‘{column}’ 열이 있는 표가 없거나 비어 있음")
        for ln, first, val in found:
            if column == "상태" and val not in STATES:
                bad.append(f"{name} {ln}행 #{first}: 상태가 ‘{val or '빈칸'}’")
            if column == "반영" and not val:
                bad.append(f"{name} {ln}행 {first}: 반영 칸이 비어 있음")

    for ln, line in enumerate(text.split("\n"), 1):
        for m in re.finditer(r"〔[^〕]*〕|\[T\d+\]", line):
            bad.append(f"원고 {ln}행: 책에 쓰지 않는 표시 {m.group(0)}")
        for m in re.finditer(r"강사|(?<!평)강의|수강생|녹음|전사본|칠판|(?:이번|이) 학교|\d+강(?![가-힣])|(?:지난|다음|이번|첫) 강(?![가-힣])", line):
            bad.append(f"원고 {ln}행: 강의가 드러나는 표현 ‘{m.group(0)}’")
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        if re.match(r"\d+\.", part) and not re.search(r"^\*\*정리 — ", part, re.M):
            bad.append(f"원고: ‘{part.splitlines()[0]}’에 정리 표가 없음")

    files = [a.md] + sorted(glob.glob(os.path.join(a.work, "*.md")))
    if a.names:
        allow = {x.strip() for x in a.allow.split(",") if x.strip()}
        names = {x.strip() for x in open(a.names, encoding="utf-8") if x.strip()} - allow
        if not names and not allow:
            bad.append("이름 파일이 비어 있음")
        folder = os.path.dirname(os.path.abspath(a.names))
        r = subprocess.run(["git", "-C", folder, "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
        if r.stdout.strip() == "true":
            bad.append("이름 파일이 저장소 안에 있음 — 밖으로 옮길 것")
        for f in files:
            for ln, line in enumerate(open(f, encoding="utf-8"), 1):
                bad += [f"{os.path.basename(f)} {ln}행: 수강생 이름 ‘{n}’" for n in names if n in line]
    for f in files:
        for ln, line in enumerate(open(f, encoding="utf-8"), 1):
            if re.search(r"01\d[- ]?\d{3,4}[- ]?\d{4}|[\w.]+@[\w-]+\.\w+", line):
                bad.append(f"{os.path.basename(f)} {ln}행: 전화번호나 전자우편으로 보임")

    if bad:
        print("\n".join(bad))
        print(f"막힘: {len(bad)}건 — 해결한 뒤 PDF를 만든다")
        raise SystemExit(1)
    print("통과. 도구가 못 찾는 것(누구인지 짐작되는 사연, 앞뒤가 어긋나는 말)은 읽으며 확인한다")


if __name__ == "__main__":
    main()
