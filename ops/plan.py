#!/usr/bin/env python3
"""今夜つくる問題の配分を決める（自動作成は必ずこの配分に従う）。
使い方: python3 ops/plan.py [合計数=600]
- 校種・教科ごとに「目標まで残り何問か」に比例して配分する（遅れている教科ほど多い）。
- 残りがある教科には毎回最低 MIN 問を配分し、どの教科も毎日少しずつ増えるようにする。
- 専門教科は「学習指導要領」の分野が全体の 15% 以上になるまで、その日の配分の一部をそこに回す。
- 各教科の中では、問題数の少ない分野を優先する（既存の分野一覧と数も出す）。
"""
import json, re, sys, math, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
MIN = 10
LAW_SHARE = 0.15  # 専門教科の学習指導要領の割合の目安

targets = {}
for line in open(ROOT / "ops/README.md", encoding="utf-8"):
    m = re.match(r"\| (教職教養|一般教養|専門教養) \| (.+?) \| (\d+) \|", line)
    if m:
        targets[m.group(2)] = (m.group(1), int(m.group(3)))

qs = json.load(open(ROOT / "questions.json", encoding="utf-8"))
cnt = collections.Counter(q["s"] for q in qs)
fields = collections.defaultdict(collections.Counter)
for q in qs:
    fields[q["s"]][q["f"]] += 1

# 目標表は「第1段階」。全教科が届いたら、目標を2倍・3倍…と自動で引き上げて増やし続ける
stage = 1
while all(cnt.get(s, 0) >= t * stage for s, (_, t) in targets.items()):
    stage += 1
if stage > 1:
    targets = {s: (k, t * stage) for s, (k, t) in targets.items()}
    print(f"（第{stage}段階：目標を表の{stage}倍として配分）")
rem = {s: max(0, t - cnt.get(s, 0)) for s, (_, t) in targets.items()}
# README の「## 優先」節の「- 教科名: 問数」は、その日の最低配分として扱う（ユーザーの要望など）
prio, inprio = {}, False
for line in open(ROOT / "ops/README.md", encoding="utf-8"):
    if line.startswith("## "):
        inprio = line.strip() == "## 優先"
    elif inprio:
        m = re.match(r"- (.+?)[:：]\s*(\d+)", line.strip())
        if m and m.group(1) in targets:
            prio[m.group(1)] = int(m.group(2))
NO_LAW = {"養護教諭", "栄養教諭"}
active = [s for s in rem if rem[s] > 0]

alloc = {s: min(rem[s], max(MIN, prio.get(s, 0))) for s in active}
left = N - sum(alloc.values())
pool = {s: rem[s] - alloc[s] for s in active}
tot = sum(pool.values())
if left > 0 and tot > 0:
    for s in active:
        alloc[s] += min(pool[s], int(left * pool[s] / tot))
# 端数は残りの多い教科へ
left = N - sum(alloc.values())
for s in sorted(active, key=lambda s: -(rem[s] - alloc[s])):
    if left <= 0:
        break
    if alloc[s] < rem[s]:
        alloc[s] += 1
        left -= 1

out = []
for s in sorted(active, key=lambda s: -alloc[s]):
    kubun, t = targets[s]
    a = alloc[s]
    note = ""
    law = sum(v for f, v in fields[s].items() if "指導要領" in f)
    if kubun == "専門教養" and s not in NO_LAW:
        need = max(0, math.ceil(LAW_SHARE * (cnt.get(s, 0) + a)) - law)
        need = min(need, a // 3)
        if need:
            note = f"うち学習指導要領 {need}問以上"
    mix = f"レベル：初級{round(a*.2)}・中級{round(a*.4)}・上級{a-round(a*.2)-round(a*.4)}（目安）／うち正誤問題 {math.ceil(a*.2)}問以上"
    note = (note + "　" if note else "") + mix
    fl = ", ".join(f"{f}{v}" for f, v in sorted(fields[s].items(), key=lambda kv: kv[1])) or "（まだなし）"
    out.append({"s": s, "now": cnt.get(s, 0), "target": t, "make": a, "law_min": note, "fields_few_first": fl})
    print(f"■ {s}：{a}問（現在 {cnt.get(s,0)}／目標 {t}）{('　' + note) if note else ''}\n   既存の分野（少ない順）：{fl}")
print(f"合計 {sum(alloc.values())}問")
json.dump(out, open("/tmp/plan.json", "w"), ensure_ascii=False, indent=1)
