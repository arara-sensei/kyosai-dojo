#!/usr/bin/env python3
"""あらら先生の教採道場：新しい問題バッチを questions.json に結合する。
使い方: python3 merge.py questions.json batch.json [batch2.json ...]
batch.json は [{"k":区分,"s":校種・教科,"f":分野,"q":問題,"a":正解,"w":[誤1,誤2,誤3],"e":解説,"src":根拠(任意)}, ...]
id は一度付けたら二度と変えない（問題文を直しても同じ id のまま）。新しい問題には重複しない乱数 id を付ける。
チェック: 必須項目・選択肢の重複・区分名・既存との重複（同一文、または酷似かつ同じ正解）。
問題があるものは結合せず rejected.json に書き出す。
"""
import json, sys, uuid, difflib, collections, datetime
TODAY = (datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))).strftime("%Y-%m-%d")  # JST

KUBUN = {"教職教養", "一般教養", "専門教養"}

def norm(s):
    return "".join(str(s).split())

def main():
    base_path, batches = sys.argv[1], sys.argv[2:]
    base = json.load(open(base_path))
    ids = {x["id"] for x in base}
    texts = {norm(x["q"]) for x in base}
    by_ans = collections.defaultdict(list)
    for x in base:
        by_ans[norm(x["a"])].append(norm(x["q"]))
    added, rejected = [], []
    for bp in batches:
        for x in json.load(open(bp)):
            why = None
            for k in ("k", "s", "f", "q", "a", "e"):
                if not str(x.get(k, "")).strip():
                    why = f"empty {k}"
            if not why and x["k"] not in KUBUN:
                why = "bad kubun"
            if not why and (len(x.get("w", [])) != 3 or len({norm(o) for o in [x["a"], *x["w"]]}) != 4):
                why = "options must be 4 distinct"
            if not why:
                if norm(x["q"]) in texts:
                    why = "duplicate question text"
            if not why:
                nq = norm(x["q"])
                for old in by_ans[norm(x["a"])]:
                    if difflib.SequenceMatcher(None, nq, old).ratio() > 0.85:
                        why = "near-duplicate of existing"
                        break
            if why:
                rejected.append({"why": why, **x})
                continue
            if x["k"] != "専門教養":
                x["s"] = x["k"]
            x["id"] = uuid.uuid4().hex[:8]
            while x["id"] in ids:
                x["id"] = uuid.uuid4().hex[:8]
            ids.add(x["id"])
            texts.add(norm(x["q"]))
            by_ans[norm(x["a"])].append(norm(x["q"]))
            x["d"] = x.get("d") or TODAY  # 追加日（アプリの「今日の問題」に使う）
            base.append({k: x[k] for k in ("k", "s", "f", "q", "a", "w", "e", "src", "lv", "t", "id", "d", "rv", "ex") if k in x})
            added.append(x)
    json.dump(base, open(base_path, "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(rejected, open("rejected.json", "w"), ensure_ascii=False, indent=1)
    c = collections.Counter(x["s"] for x in base)
    print(f"added {len(added)}, rejected {len(rejected)}, total {len(base)}")
    for r in rejected[:20]:
        print("  REJECT", r["why"], r["q"][:40])
    for s, n in sorted(c.items(), key=lambda t: -t[1]):
        print(f"  {s}: {n}")

if __name__ == "__main__":
    main()
