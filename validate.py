#!/usr/bin/env python3
"""questions.json の形式チェック（GitHub Actions と自動作成の両方で使う）。
使い方: python3 validate.py questions.json [以前の questions.json]
2つ目を渡すと、以前あった id が消えていないか（削除以外で id が変わっていないか）も確認する。"""
import json, sys
KUBUN = {"教職教養", "一般教養", "専門教養"}
def norm(s): return "".join(str(s).split())
d = json.load(open(sys.argv[1]))
err = []
if not isinstance(d, list) or len(d) < 100:
    err.append("問題が100問未満、またはリストではありません")
ids = set()
for i, x in enumerate(d):
    tag = f"#{i} {x.get('id','?')}"
    for k in ("k", "s", "f", "q", "a", "e", "id"):
        if not str(x.get(k, "")).strip(): err.append(f"{tag}: {k} が空")
    if x.get("k") not in KUBUN: err.append(f"{tag}: 区分が不正")
    w = x.get("w", [])
    if len(w) != 3 or len({norm(o) for o in [x.get("a",""), *w]}) != 4: err.append(f"{tag}: 選択肢が4つの別々の文になっていない")
    if x.get("id") in ids: err.append(f"{tag}: id が重複")
    ids.add(x.get("id"))
if len(sys.argv) > 2:
    old = {x["id"] for x in json.load(open(sys.argv[2]))}
    gone = old - ids
    if len(gone) > max(20, len(old) // 20):
        err.append(f"以前の id が {len(gone)} 件消えています（id を付け直していないか確認）")
for e in err[:50]: print("NG", e)
print(f"{len(d)}問 / エラー {len(err)}件")
sys.exit(1 if err else 0)
