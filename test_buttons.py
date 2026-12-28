"""Presses every button of the built app, with a stand-in for Gradio and a pretend Patram that copies perfectly.
test_app.py checks what the app's methods do. This checks that the screen calls them, with the right boxes in and out."""
import ast
import collections
import json
import pathlib
import sys
import types

from PIL import Image

R = pathlib.Path(__file__).parent


class Box:
    """One thing on the screen: it holds a value and remembers what runs when it is pressed, changed or submitted."""
    def __init__(self, *args, **kw):
        self.kind, self.label, self.runs = None, kw.get("label") or (args[0] if args and isinstance(args[0], str) else None), {}
        self.now = {"value": kw.get("value"), "visible": kw.get("visible", True), "choices": kw.get("choices", [])}

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False

    def on(self, event, fn, inputs=None, outputs=None, **_):
        as_list = lambda x: [] if x is None else list(x) if isinstance(x, (list, tuple)) else [x]
        assert callable(fn), f"{self.label}: {event} does not run a function"
        ins, outs = as_list(inputs), as_list(outputs)
        assert all(isinstance(x, Box) for x in ins + outs), f"{self.label}: {event} uses something that is not on the screen"
        self.runs[event] = (fn, ins, outs)

    def __getattr__(self, event):
        if event in ("click", "submit", "change", "load", "tick"):
            return lambda *a, **k: self.on(event, *a, **k)
        raise AttributeError(event)

    def do(self, event="click"):
        """What Gradio does: read the boxes, call the function, and put each answer in its box."""
        fn, ins, outs = self.runs[event]
        got = fn(*[x.now["value"] for x in ins])
        got = [got] if len(outs) == 1 else list(got)
        assert len(got) == len(outs), f"{self.label}: {len(got)} answers for {len(outs)} boxes"
        for box, new in zip(outs, got):
            box.now.update(new if isinstance(new, Update) else {"value": new})


class Update(dict):
    pass


screen = collections.defaultdict(list)


def make(kind):
    def new(*args, **kw):
        b = Box(*args, **kw)
        b.kind = kind
        screen[kind].append(b)
        return b
    return new


gradio = types.ModuleType("gradio")
gradio.__getattr__ = make
gradio.update = lambda **kw: Update(kw)
sys.modules["gradio"] = gradio
import app  # noqa: E402  (after the stand-in is in place)

d = json.loads((R / "test2/papers.json").read_text(encoding="utf-8"))
P, T = d["papers"], d["truth"]
copy = lambda k: "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in P[k]["rows"])


class Pretend:
    readers = [0]

    def read(self, image, prompt=None, limit=0):
        return copy(self.page) if prompt is None else "NOT ON THIS PAGE"


# No name in the screen's code is used twice for different things: that is how the Send button broke
ui = next(x for x in ast.parse((R / "app.py").read_text(encoding="utf-8")).body if isinstance(x, ast.FunctionDef) and x.name == "ui")
names = collections.Counter()


def collect(node):
    for x in ast.iter_child_nodes(node):
        if isinstance(x, ast.FunctionDef):
            names[x.name] += 1
        elif not isinstance(x, (ast.Lambda, ast.ListComp, ast.GeneratorExp)):
            names.update([x.id] if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store) else [])
            collect(x)


collect(ui)
assert len(names) > 30 and not [n for n, k in names.items() if k > 1], [n for n, k in names.items() if k > 1]

app.meaning = lambda: None
p = Pretend()
h = "H002"
m = T[h]
live = app.App(p, {k: copy(k) for k in P if k[0] == "M"})
blocks = app.ui(live)
find = lambda kind, label: next(b for b in screen[kind] if b.label == label)
button = lambda label: find("Button", label)
picture = lambda k: Image.open(R / f"test2/{k}.jpg")

# The nurse: find the family, send it to the police, and see what happens next
p.page = h
button("Find the family").do()          # no photo yet: nothing breaks
assert not button("Send to the police station").now["visible"]
find("Image", "Photo of the hospital sheet").now["value"] = picture(h)
button("Find the family").do()
send, keep, told = button("Send to the police station"), button("No family yet: keep this patient on file"), find("Textbox", "What happens next")
assert send.now["visible"] and keep.now["visible"] and "Unknown" in find("Textbox", "What Patram copied from the page").now["value"]
send.do()
assert told.now["value"].startswith("Case 1") and told.now["visible"] and not send.now["visible"], told.now

# The police officer: every station can open its list, and the right one confirms
me = find("Dropdown", "Your police station")
officer = [b for b in screen["Dropdown"] if b.label == "Your police station"][1]
officer.now["value"] = live.station[m]
officer.do("change")
cases, pick = find("Dropdown", "Cases, newest first"), find("Radio", "Which report is this patient?")
assert cases.now["value"] == 1 and any(m in str(x) for x in pick.now["choices"]), pick.now
cases.do("change")
pick.now["value"] = next(x for x in pick.now["choices"] if m in str(x))
button("Save my answer").do()
screen["Timer"][0].do("tick")
assert "The family can be called" in told.now["value"], told.now["value"]
blocks.do("load")

# No family yet: the patient stays on file
button("Find the family").do()
keep.do()
assert told.now["value"].startswith("On file"), told.now

# A question, a new report, and a document
ask = [b for b in screen["Button"] if b.label == "Ask"]
question = [b for b in screen["Textbox"] if b.label == "Question, in English, Hindi or Bengali"]
question[0].now["value"] = "Who has this: red birthmark on left cheek?"
for run in (lambda: ask[0].do(), lambda: question[0].do("submit")):
    run()
    assert "Page M" in screen["HTML"][1].now["value"]
p.page = m
find("Image", "Photo of the missing-person report").now["value"] = picture(m)
button("Add report").do()
assert find("Textbox", "Result").now["value"].startswith("Added as NEW1")
read = button("Read the documents")
read.do()
assert find("Textbox", "Pages read").now["value"] == "Add a PDF or photo first."
question[1].now["value"] = "Who is the president of France?"
ask[1].do()

pressed = [b.label for b in screen["Button"]]
assert all(b.runs for b in screen["Button"]), [b.label for b in screen["Button"] if not b.runs]
print("BUTTON CHECKS PASSED:", len(pressed), "buttons")
