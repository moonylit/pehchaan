"""Checks questions over any documents, with a pretend Patram that sometimes makes things up."""
import tempfile, threading
from PIL import Image, ImageDraw
from docs import Documents, pages_of
T = ["Water supply notice. The office opens at 9 am on weekdays. Late fee is Rs 40 per month.", "राशन कार्ड सूचना। आवेदन की अंतिम तिथि 15 मार्च 2026 है। शुल्क नहीं लगेगा।", "Library rules. A member may borrow four books for fourteen days."]
f = tempfile.mkdtemp() + "/notice.pdf"; ims = []
for i in range(3): im = Image.new("RGB", (600, 800), "white"); ImageDraw.Draw(im).rectangle((0, 0, 20 + i * 100, 20), fill="black"); ims.append(im)
ims[0].save(f, save_all=True, append_images=ims[1:]); P = pages_of([f]); assert [n for n, _ in P] == [f"notice.pdf, page {i}" for i in (1, 2, 3)] and max(P[0][1].size) > 1500
page = lambda im: min(2, max(x for x in range(0, im.width, 10) if im.getpixel((x, 5))[0] < 100) * 600 // im.width // 100)
class Pretend:
    readers = [0, 0]; busy = 0
    def read(self, im, prompt=None, limit=0):
        i = page(im)
        if not prompt: return T[i]
        if "late fee" in prompt and i == 0: return "ANSWER: Rs 40 per month\nQUOTE: Late fee is Rs 40 per month"
        if "last date" in prompt and i == 1: return "ANSWER: 15 March 2026\nQUOTE: आवेदन की अंतिम तिथि 15 मार्च 2026 है"
        if "swimming" in prompt: return "ANSWER: 6 am\nQUOTE: The swimming pool opens at 6 am"          # made up
        return "NOT ON THIS PAGE"
d = Documents(Pretend()); d.add(P); a = d.ask("How much is the late fee?"); assert a["found"] and a["page"].endswith("page 1") and "40" in a["answer"], a
a = d.ask("What is the last date to apply for a ration card?"); assert a["found"] and a["page"].endswith("page 2") and "अंतिम" in a["quote"], a
assert not d.ask("When does the swimming pool open?")["found"]; assert not d.ask("Who is the president of France?")["found"]; assert not Documents(Pretend()).ask("x")["found"]
a = d.ask('What does it say about "four books for fourteen days"?'); assert a["found"] and a["by"] == "search" and a["page"].endswith("page 3") and "four books" in a["quote"], a          # Patram declines, the words are there
from docs import reply
assert reply('1\n"Late fee is Rs 40"') == ("Late fee is Rs 40", "Late fee is Rs 40") and reply("ANSWER: 40\nQUOTE: fee is 40") == ("40", "fee is 40") and reply("NOT ON THIS PAGE") is None and reply("NONE") is None and reply("") is None
from patram import Patram
seen = []; hold = threading.Barrier(2, timeout=5); p = Patram([lambda *a: (hold.wait(), "a")[1], lambda *a: (hold.wait(), "b")[1]]); ts = [threading.Thread(target=lambda: seen.append(p.read(None))) for _ in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]; assert sorted(seen) == ["a", "b"]
print("DOCUMENT CHECKS PASSED")
