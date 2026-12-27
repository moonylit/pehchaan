"""Two questions a careful reader asks of any result: could it be luck, and what does it cost?"""
import json
import pathlib
from math import comb

T4_DOLLARS_AN_HOUR = 0.35  # one T4 on Google Cloud, on-demand list price, October 2026. The machine around it costs extra


def paired(ours, theirs):
    """The exact sign test on the same patients (McNemar): won, lost, and how often luck alone gives a gap this big."""
    won, lost = sum(a and not b for a, b in zip(ours, theirs)), sum(b and not a for a, b in zip(ours, theirs))
    n = won + lost
    return won, lost, min(1.0, 2 * sum(comb(n, i) for i in range(max(won, lost), n + 1)) / 2 ** n)


def compare(papers, truth, top, ours):
    """Each way of searching against ours, patient by patient, and split by whether the two papers are in one language."""
    known = [h for h in truth if truth[h]]
    right = {name: [first[h] == truth[h] for h in known] for name, first in top.items()}
    same = [papers[h]["lang"] == papers[truth[h]]["lang"] for h in known]
    out = {}
    print(f"\n   Right report first, by language of the two papers{'':10}same language   two languages   against Pehchaan, patient by patient")
    for name, r in right.items():
        s, d = sum(a for a, b in zip(r, same) if b), sum(a for a, b in zip(r, same) if not b)
        out[name] = dict(same=[s, sum(same)], different=[d, len(same) - sum(same)])
        said = ""
        if name != ours and "Perfect" not in name:
            won, lost, p = out[name]["paired"] = paired(right[ours], r)
            said = f"Pehchaan alone right {won}, other alone right {lost}, p = {p:.4f}"
        print(f"   {name:58} {s:>2}/{sum(same)}            {d:>2}/{len(same) - sum(same)}           {said}".rstrip())
    bengali = [2 in (papers[h]["lang"], papers[truth[h]]["lang"]) for h in known]
    print("   One of the two papers in Bengali, or neither:")
    for name, r in right.items():
        w, o = sum(a for a, b in zip(r, bengali) if b), sum(a for a, b in zip(r, bengali) if not b)
        out[name]["with_bengali"], out[name]["without_bengali"] = [w, sum(bengali)], [o, len(known) - sum(bengali)]
        print(f"   {name:58} {w:>2}/{sum(bengali)} with     {o:>2}/{len(known) - sum(bengali)} without")
    return out


def speed(folder):
    """GPU seconds a page. Two pages are read at once on two GPUs, so pages a minute counts both."""
    out = {}
    for file, name in (("test2_copies.json", "Short form, copied"), ("test2_one_step.json", "Short form, English fields"), ("bafco_copies.json", "Dense government form, copied")):
        f = pathlib.Path(folder) / file
        if not f.exists():
            continue
        t = sorted(x["seconds"] for x in json.loads(f.read_text(encoding="utf-8")).values())
        mean = sum(t) / len(t)
        out[name] = dict(pages=len(t), mean=round(mean, 1), median=t[len(t) // 2], slowest=t[-1], pages_a_minute_on_two=round(120 / mean, 1) if mean else None, dollars_a_thousand=round(mean / 3.6 * T4_DOLLARS_AN_HOUR, 2))
        s = out[name]
        print(f"{name:32} {s['pages']} pages   {s['mean']} s a page on one GPU (slowest {s['slowest']})   {s['pages_a_minute_on_two']} pages a minute on two   ${s['dollars_a_thousand']} of T4 time for 1,000 pages")
    return out
