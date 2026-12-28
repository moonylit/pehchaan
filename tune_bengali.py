"""Chooses the two limits in bengali.py on practice people only, never on the 120 test papers.
The misreadings are real: they are the letters that differ between Patram and Tesseract on BaFCo's Bangla government forms."""
import collections, difflib, json, pathlib, random, re, sys
from concurrent.futures import ProcessPoolExecutor
import reader
import bengali
from ask import Library
from evaluate import pehchaan
from people import MK, S, WORD, make
from reader import MARKS, read

R = pathlib.Path(__file__).parent
WORDS = re.compile("[\u0980-\u09ff]+")


def misreadings():
    """(letters printed, letters Patram wrote) -> how often, on words both readers saw at the same place"""
    patram = json.loads((R / "results/patram/bafco_copies.json").read_text(encoding="utf-8"))
    tesseract = json.loads((R / "results/bafco_tesseract.json").read_text(encoding="utf-8"))["text"]
    out = collections.Counter()
    for k in patram:
        if k[:2] != "bn":
            continue
        a, b = WORDS.findall(str(tesseract[k])), WORDS.findall(patram[k]["text"])
        for op, i, j, x, y in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op != "replace" or j - i != y - x:
                continue
            for p, q in zip(a[i:j], b[x:y]):
                m = difflib.SequenceMatcher(None, p, q)
                if len(p) > 2 and m.ratio() >= .55:
                    out.update((p[s:e], q[u:v]) for o, s, e, u, v in m.get_opcodes() if o != "equal" and e > s)
    return out


def misread(text, rate, r, table):
    """Bengali text with some words changed the way Patram changes them"""
    pairs, weight = zip(*table.items())
    def one(m):
        w = m[0]
        if r.random() < rate:
            for _ in range(40):
                a, b = r.choices(pairs, weight)[0]
                if a in w:
                    i = r.choice([x.start() for x in re.finditer(re.escape(a), w)])
                    return w[:i] + b + w[i + len(a):]
        return w
    return WORDS.sub(one, text)


def practice(rate, seeds=range(1, 9)):
    table, sets = misreadings(), []
    for seed in seeds:
        P, T = make("dev", seed)
        r = random.Random(seed)
        sets.append(({k: "".join(f"<tr><td>{misread(a, rate, r, table)}</td><td>{misread(b, rate, r, table)}</td></tr>" for a, b in p["rows"]) for k, p in P.items()}, T, {h for h in T if T[h] and P[T[h]]["lang"] == 2}))
    return sets


GUESS = (0, .25, .5, .75, 1, 1.25, 1.5)
HIDE = ["scar", "burn", "mole", "birthmark", "tattoo", "extra_finger", "white_patch", "cataract"]


def forget(kind):
    """Practice for words we do not know: takes the Bengali words for one kind of mark off the lists."""
    reader.MARKS = bengali.FROZEN["MARKS"] = {k: [w for w in v if k != kind or not bengali.is_bengali(w)] for k, v in MARKS.items()}
    bengali.closest.cache_clear()
    bengali.set_up()


def line(job):
    """One setting on the practice sets, as one line of the table"""
    name, rate, settings = job
    for k, v in (settings or {}).items():
        setattr(bengali, k, v)
    hide = (settings or {}).pop("hide", None) or (name == "frozen reader, some words unknown")
    reading, search = (read, pehchaan) if settings is None else (bengali.read_again, bengali.find_all)
    t = collections.Counter()
    for seed, (texts, truth, bn) in enumerate(practice(rate)):
        if hide:
            forget(HIDE[seed % len(HIDE)])
        s, found = search({k: reading(v) for k, v in texts.items()}, truth)
        t.update(s)
        t["bn"] += len(bn)
        t["bn_first"] += sum(found[h]["best"][0]["report"] == truth[h] for h in bn)
    if hide:
        forget(None)
    return f"{name:78} Bengali {t['bn_first']:3}/{t['bn']}   others {t['first'] - t['bn_first']}/{t['pairs'] - t['bn']}   all {t['first']}/{t['pairs']}   top 3 {t['top3']}   quiet {t['quiet']}/{t['alone']}   sure {t['sure']}, wrong {t['sure_wrong']}"


def ask_line(job):
    """The same reading, used for 120 questions about marks on each practice set. The right pages come from what was drawn on them."""
    name, rate, settings = job
    for k, v in (settings or {}).items():
        setattr(bengali, k, v)
    reading, t = read if settings is None else bengali.read_again, collections.Counter()
    for seed, (texts, _, _) in zip((1, 2, 3, 4), practice(rate, (1, 2, 3, 4))):
        P, _ = make("dev", seed)
        r, library = random.Random(seed), Library(texts, {k: reading(v) for k, v in texts.items()})
        says = lambda k, side, w, g: MK["dev"][k][g].format(s=S[side][g], w=WORD["dev"][w][g]).lower()
        for _ in range(120):
            k, side, w, g = r.randrange(len(MK["dev"])), r.choice(["left", "right"]), r.randrange(len(WORD["dev"])), r.choice([0, 1, 2])
            right = {p for p, x in P.items() if says(k, side, w, x["lang"]) in x["rows"][4][1].lower()}
            got = {x["page"] for x in library.ask(("Who has this: {}?", "किसके पास है: {}?", "কার আছে: {}?")[g].format(says(k, side, w, g)), limit=999)["pages"]}
            t.update(answerable=bool(right), some=bool(right & got), every=bool(right) and right <= got, pages=len(right), cited=len(got), wrong=len(got - right), none=not right, quiet=not right and not got)
    return f"{name:44} a right page {t['some']}/{t['answerable']}   every right page {t['every']}/{t['answerable']}   right pages {t['cited'] - t['wrong']}/{t['pages']}   wrong {t['wrong']} of {t['cited']} cited   'not found' said rightly {t['quiet']}/{t['none']}"


if __name__ == "__main__":
    print("Practice people only (seeds 1 to 8), with Bengali words changed the way Patram changes them")
    print(len(misreadings()), "kinds of misreading, most common (printed, written):", ", ".join(f"{a} {b or '-'}" for (a, b), _ in misreadings().most_common(12)))
    keys = ("LIMIT", "LEAD", "SIDE_LIMIT", "HALF_READ", "GUESSED", "USE_MORE")
    base = {k: getattr(bengali, k) for k in keys}
    base["USE_MORE"] = False
    tries = [dict(base, **x) for x in [{}] + [dict(LIMIT=a, LEAD=b) for a in (.25, .34, .4, .5) for b in (0, .1, .2) if (a, b) != (.4, .1)] + [dict(SIDE_LIMIT=x) for x in (0, .4, .7)] + [dict(GUESSED=x) for x in GUESS if x != base["GUESSED"]] + [dict(USE_MORE=True)]]
    halves = [dict(base, HALF_READ=x, hide=True) for x in (0, .5, 1, 1.5, 2)]
    if "--half" in sys.argv:
        tries = [base]
    say = lambda s: "words {LIMIT} lead {LEAD} sides {SIDE_LIMIT} half-read {HALF_READ} guessed -{GUESSED} more {USE_MORE}".format(**s)
    jobs = [("frozen reader", rate, None) if s is None else (say(s), rate, s) for rate in (0, .2, .4) for s in [None] + (tries if rate else tries[:1])]
    jobs += [j for rate in (.2, .4) for j in [("frozen reader, some words unknown", rate, None)] + [("some words unknown, half-read {HALF_READ}".format(**s), rate, s) for s in halves]]
    last = None
    with ProcessPoolExecutor() as pool:
        for (_, rate, _), text in zip(jobs, pool.map(line, jobs)):
            if rate != last:
                print(f"\n{rate:.0%} of Bengali words misread")
                last = rate
            print(text, flush=True)
        print("\nThe same setting, for questions about marks")
        for rate in (0, .2, .4):
            print(f"{rate:.0%} of Bengali words misread")
            for text in pool.map(ask_line, [("frozen reader", rate, None), ("read again", rate, base)]):
                print(text, flush=True)
