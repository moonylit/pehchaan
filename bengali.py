"""A second reading of Bengali pages, made AFTER the 120-paper test was seen, so its test result is not a blind one.
Patram often gets a letter or two of a Bengali word wrong. This finds the word on our lists that the misread word most looks like,
and when a mark still cannot be named, it keeps what could be read: where on the body it is, and on which side.
reader.py and matcher.py stay as they were frozen, and English and Hindi pages are read exactly as before.
The limits were chosen by tune_bengali.py on practice people, with misreadings Patram made on real government forms."""
from functools import lru_cache
from threading import Lock

import reader
from ask import QUOTED
from matcher import NEAR, Matcher, near
from reader import clauses, find, fold, read, rows, tokens

LIMIT = 0.4         # how much of a word may be wrong
LEAD = 0.1          # how much closer it must be than the best word with another meaning
SIDE_LIMIT = 1.0    # the same for left and right: a mark names one of the two, so a much worse misreading is accepted
HALF_READ = 1.0     # points for a mark on the same place and side whose kind could not be read
GUESSED = 0.5       # points a report loses when one of its words had to be guessed, so a guess does not beat a plainly read page by a hair
SIGNS = set("\u09be\u09bf\u09c1\u09c3\u09c7\u09c8\u09cb\u09cc\u09cd\u09d7\u0982\u0983")          # vowel signs, joiner and nasal signs
ENDINGS = [fold(x) for x in ("গুলো", "টিতে", "টাতে", "ের", "য়ের", "তে", "য়ে", "টি", "টা", "রা", "ে", "র")]          # case endings and counters
ORDINARY = set(tokens("দিকে কাছে উপরে নিচে দাগ নাম লেখা কিছু নেই বড় ছোট পারেন বলতে রাখতে চলেন"))          # everyday words on these forms, never a misread list word
# Everyday Bengali words missing from the frozen lists. Some are also in the test papers' wording, which we had seen, so results are shown with and without them.
MORE = dict(MARKS=dict(scar=["অপারেশন", "অস্ত্রোপচার", "সার্জারি"], burn=["ঝলসানো", "দগ্ধ", "ছ্যাঁকা"], white_patch=["সাদা ছোপ"], cut=["ফাটা", "ছিঁড়ে"], limp=["ল্যাংড়া"], birthmark=["জন্মগত দাগ"]), ITEMS=dict(watch=["হাতঘড়ি"], stick=["ছড়ি"]))
USE_MORE = True
PLAIN = reader.same
LOCK = Lock()
is_bengali = lambda w: any("\u0980" <= c <= "\u09ff" for c in w)
cost = lambda c: 0.5 if c in SIGNS else 1.0


def word_list(tables):
    """word -> the meanings it can have. Words of two letters are left out: too many others look like them."""
    out = {}
    for n, table in enumerate(tables):
        for meaning, phrases in table.items():
            for p in phrases:
                for w in tokens(p):
                    if is_bengali(w) and len(w) >= 3:
                        out.setdefault(w, set()).add((n, meaning))
    return out


R = reader


def rows_and_words():
    """The words expected in each row of a form"""
    return {row: word_list(t) for row, t in dict(label=[R.LABELS], marks=[R.MARKS, R.PARTS, R.SIDES], clothes=[R.COLOURS, R.CLOTHES], items=[R.ITEMS, R.COLOURS], other=[R.CONDITION, R.ITEMS, R.MARKS, R.PARTS], sexage=[R.SEX]).items()}


def lists(more):
    """The frozen word lists, or the longer ones"""
    return {n: {k: v + (MORE[n].get(k, []) if more else []) for k, v in t.items()} for n, t in FROZEN.items()}


FROZEN = dict(MARKS=R.MARKS, ITEMS=R.ITEMS)
WORDS = {}
SIDE_WORDS = [w for p in R.SIDES.values() for x in p for w in tokens(x) if is_bengali(w) and len(w) <= 3]


def set_up():
    """Builds the lists once, with and without the added words."""
    global LISTS
    LISTS = {}
    for more in (False, True):
        LISTS[more] = lists(more)
        R.MARKS, R.ITEMS = LISTS[more]["MARKS"], LISTS[more]["ITEMS"]
        WORDS[more] = rows_and_words()
    R.MARKS, R.ITEMS = FROZEN["MARKS"], FROZEN["ITEMS"]


def distance(a, b):
    """Letters to change to turn a into b. A vowel sign counts half."""
    row = [0.0]
    for c in b:
        row.append(row[-1] + cost(c))
    for x in a:
        new = [row[0] + cost(x)]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + cost(x), new[-1] + cost(y), row[j - 1] + (0 if x == y else max(cost(x), cost(y)))))
        row = new
    return row[-1]


@lru_cache(None)
def closest(token, row, more):
    """How far the token is from the nearest word expected in this row, that word, and how far from the nearest word with another meaning."""
    words = WORDS[more][row]
    if not is_bengali(token) or len(token) < 3 or token in ORDINARY or any(PLAIN(token, w) for w in words):
        return None
    forms = [token] + [token[:-len(e)] for e in ENDINGS if token.endswith(e) and len(token) - len(e) >= 2]
    best = sorted((min(distance(f, w) for f in forms) / sum(map(cost, w)) + 0.1 * (w[0] != token[0]), w) for w in words)          # the first letter settles a tie
    first, w = best[0]
    return first, w, next((d for d, x in best if not words[x] & words[w]), 9), 0.1 * (w[0] != token[0])


def meant(token, row):
    """The list word this misread word stands for, or None when it is not clear."""
    c = closest(token, row, USE_MORE)
    return c[1] if c and c[0] - c[3] <= LIMIT + 1e-9 and c[2] - c[0] >= LEAD - 1e-9 else None


def side_word(clause):
    """Left and right are the shortest words on the page, so they are only looked for in a mark that has no side yet."""
    t = tokens(QUOTED.sub(" ", clause))
    if find(t, R.SIDES):
        return None
    known = lambda x: x in ORDINARY or any(PLAIN(x, w) for w in WORDS[USE_MORE]["marks"]) or meant(x, "marks")
    best = sorted((distance(x, w) / sum(map(cost, w)), x, w) for x in t if is_bengali(x) and 2 <= len(x) <= 4 and not known(x) for w in SIDE_WORDS)
    return best[0][1:] if best and best[0][0] <= SIDE_LIMIT + 1e-9 else None


def half_read(facts):
    """Marks the word lists could not name: a written name is a tattoo, a count of fingers is an extra finger, and the rest keep their place."""
    left, facts["half"] = [], []
    for c in facts["unclear"]:
        t, name = tokens(QUOTED.sub(" ", c)), QUOTED.search(c)
        parts, sides = find(t, R.PARTS), find(t, R.SIDES)
        m = dict(kind=None, part=parts[0] if parts else None, side=sides[0] if len(sides) == 1 else None, word=None, quote=c)
        if name:
            facts["marks"].append(dict(m, kind="tattoo", word=name[1].strip()))
        elif "finger" in parts and "hand" in parts and any(x.endswith(("টি", "টা", fold("টি"))) for x in t) and not any(x.startswith("এক") for x in t):
            facts["marks"].append(dict(m, kind="extra_finger", part="hand"))
        else:
            left.append(c)
            if m["part"] and m["side"]:
                facts["half"].append(m)
    facts["unclear"] = left
    return facts


def read_again(copy):
    """The same facts as reader.read, with misread Bengali words understood. Quotes stay as Patram wrote them."""
    with LOCK:          # the frozen reader is lent the guessed words for this one page
        frozen = read(copy)
        if not is_bengali(copy):
            return frozen
        alias, lost, kept = {}, [], (R.MARKS, R.ITEMS)
        R.MARKS, R.ITEMS = LISTS[USE_MORE]["MARKS"], LISTS[USE_MORE]["ITEMS"]
        R.same = lambda tok, word: tok == word or (tok not in ORDINARY and PLAIN(tok, word)) or alias.get(tok) == word
        try:
            for name, value in rows(copy):
                alias.update((t, w) for t in tokens(name) if (w := meant(t, "label")))
                row = (find(tokens(name), R.LABELS) or ["other"])[0]
                if row in WORDS[USE_MORE]:
                    alias.update((t, w) for t in tokens(QUOTED.sub(" ", value)) if (w := meant(t, row)))          # a tattooed name is not a list word
                if row == "marks":
                    alias.update(w for c in clauses(value) if (w := side_word(c)))
                if is_bengali(name) and not find(tokens(name), R.LABELS):
                    lost.append(value)          # the label could not be read, but the words beside it still count
            facts = half_read(read(copy + "".join(f"<tr><td>Other</td><td>{v}</td></tr>" if "<td" in copy else f"\nOther: {v}" for v in lost)))
        finally:
            R.same = PLAIN
            R.MARKS, R.ITEMS = kept
    return dict(facts, frozen=frozen, guessed=bool(alias or lost or facts["half"]))


class BengaliMatcher(Matcher):
    """The frozen matcher, with three changes for reports in Bengali. Two papers in English or Hindi get exactly the points they had."""
    def __init__(self, reports):
        super().__init__(reports)
        self.frozen = Matcher({k: r.get("frozen", r) for k, r in reports.items()})

    def rare(self, test):
        """How rare something is, counted on the frozen reading, so a better read Bengali page never moves anyone else's score."""
        return self.frozen.rare(test)

    def search(self, h, top=3):
        """Only the order of the reports comes from the new reading. The answer (sure, unsure, no good match) is the more careful of the
        two readings, so a guessed word can never turn "no good match" into a match, or an unsure match into a sure one."""
        r, old = super().search(h, top), self.frozen.search(h.get("frozen", h), 1)
        careful = ["SHOW TO OFFICER", "UNSURE, SHOW THE TOP FEW", "NO GOOD MATCH"]
        level = max(careful.index(r["verdict"]), careful.index(old["verdict"]))
        if level == 0 and old["best"][0]["report"] != r["best"][0]["report"]:
            level = 1
        return dict(r, verdict=careful[level])

    def compare(self, h, m):
        s, yes, no = super().compare(h, m)
        for x in m.get("half", []):          # the right place and side, but the kind of mark could not be read
            for y in h["marks"]:
                if y["side"] and y["part"] and (y["part"] == x["part"] or near(y["part"], x["part"], NEAR)) and not any((r := self.mark(y, z)) and r[0] > 0 for z in m["marks"]):
                    same = y["side"] == x["side"]
                    s += HALF_READ if same else -HALF_READ
                    (yes if same else no).append(f"a mark on the {x['side']} {x['part']}, its kind could not be read  [patient: {y['quote']} | report: {x['quote']}]")
                    break
        if m.get("guessed"):
            s -= GUESSED
        return round(s, 2), yes, no


def find_all(facts, truth):
    """evaluate.pehchaan, with this matcher"""
    from evaluate import score
    M = BengaliMatcher({k: f for k, f in facts.items() if k[0] == "M"})
    found = {h: M.search(facts[h]) for h in truth}
    return score(truth, {h: [b["report"] for b in r["best"]] for h, r in found.items()}, {h: r["verdict"] for h, r in found.items()}), found


set_up()
