#!/usr/bin/env bash
# PDF를 만드는 데 필요한 파이썬 패키지와 글꼴을 준비한다.
# usage: setup.sh <글꼴 폴더>
set -euo pipefail
mkdir -p "$1"; cd "$1"
python3 -c 'import markdown_it, playwright, pymupdf' 2>/dev/null || python3 -m pip install -q markdown-it-py playwright pymupdf
for f in noto-serif-kr noto-sans-kr; do
  ls -d fontsource-$f-*/package >/dev/null 2>&1 && continue
  t=$(npm pack --silent "@fontsource/$f")
  mkdir -p "${t%.tgz}"; tar xzf "$t" -C "${t%.tgz}"; rm "$t"
done
echo "준비됨: $1"
