"""Checks the second reading of Bengali pages. The examples are practice wording, not taken from the test papers."""
import json
import pathlib

import bengali
from bengali import BengaliMatcher, find_all, read_again
from evaluate import pehchaan
from matcher import Matcher
from reader import read

page = lambda marks, items="কিছু নেই", age="৬০": f"<table><tr><td>নাম</td><td>কমল পাল</td></tr><tr><td>লিঙ্গ / বয়স</td><td>পুরুষ, {age} বছর</td></tr><tr><td>শনাক্তকরণ চিহ্ন</td><td>{marks}</td></tr><tr><td>সঙ্গে জিনিস</td><td>{items}</td></tr></table>"
seen = lambda f: [(m["kind"], m["part"], m["side"], m["word"]) for m in f["marks"]]

# A page without misreadings gives the same facts as before, and nothing is guessed
clean = page("বাঁ গালে কাটা দাগ, থুতনির ডান দিকে বড় কালো তিল", "চশমা")
assert seen(read_again(clean)) == seen(read(clean)) and not read_again(clean)["guessed"]

# Wrong letters, a side word with one good letter, a written name, and a count of fingers
assert seen(read_again(page("বো গালে টিল"))) == [("mole", "cheek", "left", None)]
assert seen(read_again(page("ভান হাতে 'সীতা' লেখা উক্কি"))) == [("tattoo", "hand", "right", "সীতা")]
assert seen(read_again(page("ভান হাতে ওটি আড়ুল"))) == [("extra_finger", "hand", "right", None)]

# A mark nobody can name keeps its place, and the quote stays as Patram wrote it
half = read_again(page("বাঁ চোখে ঝঞঝঞ"))
assert [(m["part"], m["side"], m["quote"]) for m in half["half"]] == [("eye", "left", "বাঁ চোখে ঝঞঝঞ")] and half["guessed"]

# The frozen reader is put back, also for English and Hindi
assert read(page("বো গালে টিল")) == read_again(page("বো গালে টিল"))["frozen"]
for text in ("<table><tr><td>Marks</td><td>Mole on left cheek</td></tr></table>", "<table><tr><td>निशान</td><td>बाएँ गाल पर तिल</td></tr></table>"):
    assert read_again(text) == read(text)

# Two promises on the test papers: never more sure than the frozen matcher, and never a match where it said "no good match"
R = pathlib.Path(__file__).parent
d = json.loads((R / "test2/papers.json").read_text(encoding="utf-8"))
copies = {k: v["text"] for k, v in json.loads((R / "results/patram/test2_copies.json").read_text(encoding="utf-8")).items()}
_, old = pehchaan({k: read(v) for k, v in copies.items()}, d["truth"])
again = {k: read_again(v) for k, v in copies.items()}
_, new = find_all(again, d["truth"])
for h in old:
    if new[h]["verdict"] == "SHOW TO OFFICER":
        assert old[h]["verdict"] == "SHOW TO OFFICER" and old[h]["best"][0]["report"] == new[h]["best"][0]["report"], h
    assert old[h]["verdict"] != "NO GOOD MATCH" or new[h]["verdict"] == "NO GOOD MATCH", h

# English and Hindi pairs get exactly the points they had
reports = {k: f for k, f in again.items() if k[0] == "M"}
a, b = BengaliMatcher(reports), Matcher({k: read(copies[k]) for k in reports})
assert all(a.compare(again[h], reports[m]) == b.compare(read(copies[h]), b.r[m]) for h in d["truth"] for m in reports if not bengali.is_bengali(copies[m] + copies[h]))
print("BENGALI CHECKS PASSED")
