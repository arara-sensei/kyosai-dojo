#!/usr/bin/env python3
"""今回つくる問題の配分を決める（自動作成は必ずこの配分に従う）。
使い方: python3 ops/plan.py [合計数=500]

目標（2026-12-27 ユーザー決定）：
  「科目 × レベル（初級・中級・上級）」のどのマスも CELL 問以上にする。
  科目 = 専門教養の校種・教科（小学校全科・中高 数学…）と、
         教職教養・一般教養の分野（教育法規・教育心理…／国語・数学…）。
  全マスが CELL に届いたら、目標を2倍・3倍…と自動で引き上げて増やし続ける。

配分のしかた：
- マスごとの「目標まで残り何問か」に比例して配分する（遅れているマスほど多い）。
- 残りがある科目には、毎回その科目合計で最低 MIN 問を配分する（どの科目も少しずつ増える）。
- 専門教科は「学習指導要領」の分野が全体の 15% 以上になるまで、その科目の配分の一部をそこに回す。
- 各科目の2割以上は正誤問題（t: "正誤"）にする。
- README の「## 優先」節の「- 科目名: 問数」は、その科目の最低配分として扱う。
"""
import json, re, sys, math, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 500
CELL = 500
MIN = 6
LAW_SHARE = 0.15
LV = {1: "初級", 2: "中級", 3: "上級"}
NO_LAW = {"養護教諭", "栄養教諭"}

qs = json.load(open(ROOT / "questions.json", encoding="utf-8"))

def unit(q):
    """配分の単位（科目）。教職・一般は分野、専門は校種・教科。"""
    return (q["k"], q["f"]) if q["k"] in ("教職教養", "一般教養") else (q["k"], q["s"])

cnt = collections.Counter((unit(q), q.get("lv", 2)) for q in qs)
units = sorted({unit(q) for q in qs})
total_by_unit = collections.Counter(unit(q) for q in qs)
fields = collections.defaultdict(collections.Counter)  # 専門の分野の内訳
for q in qs:
    if q["k"] == "専門教養":
        fields[q["s"]][q["f"]] += 1

stage = 1
while all(cnt[(u, l)] >= CELL * stage for u in units for l in LV):
    stage += 1
goal = CELL * stage
rem = {(u, l): max(0, goal - cnt[(u, l)]) for u in units for l in LV}

prio, inprio = {}, False
for line in open(ROOT / "ops/README.md", encoding="utf-8"):
    if line.startswith("## "):
        inprio = line.strip() == "## 優先"
    elif inprio:
        m = re.match(r"- (.+?)[:：]\s*(\d+)", line.strip())
        if m:
            prio[m.group(1)] = int(m.group(2))

alloc = collections.Counter()
urem = {u: sum(rem[(u, l)] for l in LV) for u in units}
active = [u for u in units if urem[u] > 0]

def give(u, n):
    """科目 u に n 問を、レベルの残りに比例して足す。"""
    cells = [(u, l) for l in LV if rem[(u, l)] - alloc[(u, l)] > 0]
    for _ in range(n):
        if not cells:
            return
        c = max(cells, key=lambda c: rem[c] - alloc[c])
        alloc[c] += 1
        if rem[c] - alloc[c] <= 0:
            cells.remove(c)

for u in active:
    give(u, min(urem[u], max(MIN, prio.get(u[1], 0))))
left = N - sum(alloc.values())
pool = {c: rem[c] - alloc[c] for c in rem if rem[c] - alloc[c] > 0}
tot = sum(pool.values())
if left > 0 and tot > 0:
    for c, v in pool.items():
        alloc[c] += min(v, int(left * v / tot))
left = N - sum(alloc.values())
for c in sorted(rem, key=lambda c: -(rem[c] - alloc[c])):
    if left <= 0:
        break
    if rem[c] - alloc[c] > 0:
        alloc[c] += 1
        left -= 1

done = sum(1 for c in rem if rem[c] == 0)
print(f"目標：科目×レベルの各マス {goal}問（第{stage}段階）／達成 {done}/{len(rem)}マス／残り {sum(rem.values())}問")
out = []
for u in sorted(units, key=lambda u: -sum(alloc[(u, l)] for l in LV)):
    a = sum(alloc[(u, l)] for l in LV)
    if not a:
        continue
    k, name = u
    lvtxt = "・".join(f"{LV[l]}{alloc[(u, l)]}" for l in LV if alloc[(u, l)])
    nowtxt = "・".join(f"{LV[l]}{cnt[(u, l)]}" for l in LV)
    note = f"うち正誤問題 {math.ceil(a * .2)}問以上"
    if k == "専門教養" and name not in NO_LAW:
        law = sum(v for f, v in fields[name].items() if "指導要領" in f)
        need = min(max(0, math.ceil(LAW_SHARE * (total_by_unit[u] + a)) - law), a // 3)
        if need:
            note += f"・学習指導要領 {need}問以上"
    label = f"{k}｜{name}" if k != "専門教養" else name
    extra = ""
    if k == "専門教養":
        extra = "\n   既存の分野（少ない順）：" + (", ".join(f"{f}{v}" for f, v in sorted(fields[name].items(), key=lambda kv: kv[1])) or "（まだなし）")
    print(f"■ {label}：{a}問（{lvtxt}）　現在 {nowtxt}　{note}{extra}")
    out.append({"k": k, "s": name if k == "専門教養" else k, "f": None if k == "専門教養" else name,
                "make": a, "by_level": {LV[l]: alloc[(u, l)] for l in LV}, "now": {LV[l]: cnt[(u, l)] for l in LV}, "note": note})
print(f"合計 {sum(alloc.values())}問")
json.dump(out, open("/tmp/plan.json", "w"), ensure_ascii=False, indent=1)
