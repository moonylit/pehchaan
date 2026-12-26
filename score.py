"""Reads Patram's JSON answer and marks each field against the known truth."""
import json, re
FIELDS = ["name", "sex", "age", "marks", "clothes", "items"]
def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    try: d = json.loads(m.group(0)) if m else None
    except ValueError: d = None
    return {str(k).lower(): (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v)) for k, v in d.items()} if isinstance(d, dict) else None
def has(text, word):
    return re.search(r"(?<![a-z0-9])" + re.escape(word) + (r"(?![0-9])" if word.isdigit() else ""), text.lower()) is not None
def mark(case, text):
    """field -> (right?, words that were not found)"""
    d = parse(text) or {}; out = {}
    for f, groups in case["truth"].items():
        lost = [g[0] for g in groups if not any(has(d.get(f, ""), w) for w in g)]
        out[f] = (not lost, lost)
    return out
def table(cases, answers):
    print(f"{'paper':6}{'kind of page':44}" + "".join(f"{f:9}" for f in FIELDS)); tot = {f: [0, 0] for f in FIELDS}; misses = []
    for c in cases:
        r = mark(c, answers.get(c["id"], "")); row = ""
        for f in FIELDS:
            if f in r: tot[f][1] += 1; tot[f][0] += r[f][0]
            row += f"{('ok' if r[f][0] else 'MISS') if f in r else '-':9}"
            if f in r and not r[f][0]: misses.append(f"{c['id']} {f}: did not find {', '.join(r[f][1])}")
        print(f"{c['id']:6}{c['lang']:44}{row}" + ("" if parse(answers.get(c['id'], '')) else "  (answer was not valid JSON)"))
    print(f"{'':50}" + "".join(f"{str(a)+'/'+str(b):9}" for a, b in tot.values())); print("\n".join(["", "What was missed:"] + (misses or ["nothing"])))
    m = tot["marks"][0]; print(f"\nBody marks fully right on {m} of {tot['marks'][1]} papers.", "GO: build the matcher." if m >= 7 else "NOT YET: look at the misses first." if m >= 4 else "STOP: change the plan for handwriting or languages.")
    return tot
