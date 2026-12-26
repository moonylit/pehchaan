import json, pathlib
R = pathlib.Path(__file__).parent; T = lambda f: (R/f).read_text(encoding="utf-8")
md = lambda s: dict(cell_type="markdown", metadata={}, source=s); code = lambda s: dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s)
wf = lambda f: code(f"%%writefile {f}\n" + T(f))
cells = [md("# Pehchaan, test 2: 40 patients, 80 missing-person reports\nEvery person is invented. 30 patients have a family report in the pile, 10 have none, and 30 reports are look-alikes put there to fool the search.\n\n**Before you run it**\n1. Accelerator **GPU T4 x2** and Internet **On**.\n2. Add-ons > Secrets: tick **HF_TOKEN** (a Hugging Face token from an account that has access to Patram 1.5).\n3. Run All. If it stops, press Run All again in the same session: finished pages are kept."),
code("!pip install -q transformers==4.57.6 accelerate einops bitsandbytes sentence-transformers"),
wf("reader.py"), wf("matcher.py"), wf("evaluate.py"),
code('''import glob, json, os, pathlib, re, subprocess, time
hit = glob.glob("/kaggle/input/**/papers.json", recursive=True)
if not hit:          # no dataset attached: take the papers from the public repository
    if not os.path.exists("repo"): subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/moonylit/pehchaan", "repo"], check=True)
    hit = ["repo/test2/papers.json"]
FOLDER = pathlib.Path(hit[0]).parent
data = json.load(open(hit[0], encoding="utf-8")); PAPERS, TRUTH = data["papers"], data["truth"]
print(len(PAPERS), "papers,", len(TRUTH), "patients")'''),
code('''import torch
from kaggle_secrets import UserSecretsClient
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
MODEL = "bharatgenai/Patram1.5-7B"
def load(gpu):
    processor = AutoProcessor.from_pretrained(MODEL, trust_remote_code=True)
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True, llm_int8_skip_modules=["vision_tower", "adapter", "lm_head"])
    model = AutoModelForImageTextToText.from_pretrained(MODEL, trust_remote_code=True, quantization_config=quant, torch_dtype=torch.float16, device_map={"": gpu}).eval()
    def ask(image, prompt, limit):
        text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}], tokenize=False, add_generation_prompt=True)
        x = processor(text=text, images=[image], return_tensors="pt").to(model.device)
        with torch.inference_mode(): y = model.generate(**x, max_new_tokens=limit, do_sample=False)
        return processor.post_process_image_text_to_text(y[:, x["input_ids"].shape[1]:])[0].strip()
    ask.version = getattr(model.config, "_commit_hash", None); return ask
if "readers" not in globals(): readers = [load(i) for i in range(torch.cuda.device_count())]
VERSION = getattr(readers[0], "version", None); print("Patram is ready on", len(readers), "GPU(s), version", VERSION)'''),
code('''from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Lock
from PIL import Image
COPY_PROMPT = "Copy all the text on this page exactly as written, in its original language. Do not translate."
FIELDS_PROMPT = """This is a form about one person. Read the handwriting or print and answer in English, translating where needed.
Return only one JSON object with these keys: name, sex, age, place, date, marks, clothes, items, condition.
marks: every scar, tattoo, birthmark or other body mark, with the body part and left or right side.
items: things the person has with them.
Copy only what is on the page. If a value is not on the page write "NOT GIVEN". If it is there but you cannot read it write "UNREADABLE"."""
def run(prompt, limit, file):
    """Reads every page, sharing the work between the GPUs. Saves after each page."""
    done = json.load(open(file, encoding="utf-8")) if os.path.exists(file) else {}; q = Queue(); lock = Lock(); start = time.time(); bad = []; before = len(done)
    for k in PAPERS:
        if k not in done: q.put(k)
    def work(ask):
        while True:
            with lock:
                if q.empty(): return
                k = q.get()
            t = time.time()
            try: a = dict(text=ask(Image.open(FOLDER / f"{k}.jpg").convert("RGB"), prompt, limit), seconds=round(time.time() - t, 1))
            except Exception as e: bad.append(f"{k}: {e!r}"[:200]); continue
            with lock:
                done[k] = a; json.dump(done, open(file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                if len(done) % 10 == 0: print(len(done), "of", len(PAPERS), "pages,", round((time.time() - start) / 60, 1), "minutes")
    with ThreadPoolExecutor(len(readers)) as ex: list(ex.map(work, readers))
    if bad: print("PAGES THAT FAILED:", bad)
    return {k: v["text"] for k, v in done.items()}
copies = run(COPY_PROMPT, 700, "copies.json")'''),
code('''from difflib import SequenceMatcher
from reader import read, from_json, fold
from evaluate import pehchaan, word_search, score, show
missing = [k for k in PAPERS if k not in copies]
if missing: print("Not read, counted as empty pages:", missing)
copies = {k: copies.get(k, "") for k in PAPERS}; facts = {k: read(v) for k, v in copies.items()}
plain = {k: re.sub(r"<[^>]+>", " ", v) for k, v in copies.items()}; REPORTS = [k for k in PAPERS if k[0] == "M"]; all_scores = {}
def report(name, r): all_scores[name] = r; show(name, r)
print("HOW WELL PATRAM COPIED (values from the page found in the copy, letter for letter)")
for g, name in enumerate(["English", "Hindi", "Bengali"]):
    v = [(fold(b), fold(plain[k])) for k, p in PAPERS.items() if p["lang"] == g for _, b in p["rows"]]; print(f"  {name:9} {sum(a in t for a, t in v)}/{len(v)}")
print("\\nWHO DID IT FIND?"); own, results = pehchaan(facts, TRUTH); report("Pehchaan (copy, then match)", own)
report("Word search on the same copies", score(TRUTH, {h: word_search(plain, h, REPORTS) for h in TRUTH}))
try:
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu"); a = m.encode(["query: " + plain[h] for h in TRUTH], normalize_embeddings=True); b = m.encode(["passage: " + plain[k] for k in REPORTS], normalize_embeddings=True)
    report("Meaning search (multilingual-e5-small)", score(TRUTH, {h: [REPORTS[j] for j in (-(b @ a[i])).argsort()] for i, h in enumerate(TRUTH)}))
except Exception as e: print("Meaning search could not run:", repr(e)[:200])
print("\\nWHAT WENT WRONG")
for h, r in results.items():
    b = r["best"][0]; right = b["report"] == TRUTH[h] if TRUTH[h] else r["verdict"] == "NO GOOD MATCH"
    if not right or (TRUTH[h] and r["verdict"] == "NO GOOD MATCH"): print(f"{h} {r['verdict']} | chose {b['report']} ({PAPERS[b['report']]['why']}, {b['score']}) | truth {TRUTH[h]} | {b['why'][:3]}")
def save(): json.dump(dict(model=MODEL, version=VERSION, mode="4bit nf4", scores=all_scores, results=results, copies=copies), open("test2_results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
save(); print("\\nSaved test2_results.json. You can paste this cell now; the next one is a comparison.")'''),
code('''# The usual way, for comparison: ask Patram for English fields in one step, then use the same matcher.
one = run(FIELDS_PROMPT, 500, "one_step.json")
def parse(t):
    m = re.search(r"\\{.*\\}", t, re.S)
    try: d = json.loads(m.group(0)) if m else {}
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}
fields = {k: parse(one.get(k, "")) for k in PAPERS}; r1, _ = pehchaan({k: from_json({str(a).lower(): b for a, b in v.items()}) for k, v in fields.items()}, TRUTH)
report("One step: Patram fills English fields", r1); report("Pehchaan (copy, then match)", own)
lost = [k for k in PAPERS if str(fields[k].get("marks", "NOT GIVEN")) in ("NOT GIVEN", "UNREADABLE", "", "[]")]
print("Pages where one step returned no body marks although the page has them:", len(lost), "of", len(PAPERS)); print("  by language:", {n: sum(PAPERS[k]["lang"] == g for k in lost) for g, n in enumerate(["English", "Hindi", "Bengali"])})
save()''')]
nb = dict(cells=[dict(c, id=f"c{i}") for i, c in enumerate(cells)], metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python"), language_info=dict(name="python")), nbformat=4, nbformat_minor=5)
(R/"pehchaan_test2.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
