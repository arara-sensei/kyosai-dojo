#!/usr/bin/env python3
"""レベル（lv）と出題形式（t）の付け足し。
使い方: python3 ops/tag.py questions.json
- lv が無い問題に、文の長さや問い方から推定したレベルを付け、"lvx": 1（推定）の印を付ける。
  推定の印がある問題は、毎晩の自動作成で少しずつ見直して正式なレベルにする（ops/README.md「レベル」）。
- t が無く、問い方が「正しいもの／誤っているもの／適切なもの…」で選択肢がすべて文になっている問題に "t": "正誤" を付ける。
- 新しく作る問題は、作問担当が lv と（正誤なら）t を付ける。この推定は使わない。
"""
import json, re, sys

P = sys.argv[1] if len(sys.argv) > 1 else "questions.json"
d = json.load(open(P))
SEIGO = re.compile(r"正しいもの|誤っているもの|誤りを含むもの|適切なもの|適切でないもの|不適切なもの|正しい組合せ|正しい組み合わせ")
LIST = re.compile(r"(^|\n)\s*[アイウエ][　 .．:：、]")
HARD = re.compile(r"第[0-9０-９一二三四五六七八九十百]+条.*(第[0-9０-９一二三四五六七八九十]+項|号)|（\s*）|\(\s*\)|内容の取扱い|学年|告示|答申|施行規則|通知|改正|割合|[0-9０-９]+(年|％|%|人|件|倍)")

def is_seigo(x):
    opts = [x["a"], *x["w"]]
    return bool(LIST.search(x["q"])) or (bool(SEIGO.search(x["q"])) and min(len(o) for o in opts) >= 15)

def guess(x):
    q, opts = x["q"], [x["a"], *x["w"]]
    s = 0
    if x.get("t") == "正誤": s += 2
    if len(q) >= 70: s += 1
    if len(q) >= 110: s += 1
    if HARD.search(q) or HARD.search(x["a"]): s += 1
    if sum(len(o) for o in opts) / 4 >= 18: s += 1
    if len(q) >= 45: s += 1
    if len(q) < 30 and max(len(o) for o in opts) <= 10: s -= 1
    return 1 if s <= 0 else 2 if s <= 2 else 3

nt = nl = 0
for x in d:
    if "t" not in x and is_seigo(x):
        x["t"] = "正誤"; nt += 1
    if "lv" not in x:
        x["lv"] = guess(x); x["lvx"] = 1; nl += 1
json.dump(d, open(P, "w"), ensure_ascii=False, separators=(",", ":"))
from collections import Counter
c = Counter(x["lv"] for x in d)
print(f"正誤 +{nt}（計 {sum(x.get('t')=='正誤' for x in d)}）／レベル推定 +{nl}／初級{c[1]}・中級{c[2]}・上級{c[3]}")
