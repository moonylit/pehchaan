"""Patram 1.5 reads the pages. Uses every GPU it finds, saves after each page, and never reads the same page twice."""
import json, os, pathlib, time
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
from threading import Lock
MODEL = "bharatgenai/Patram1.5-7B"; REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"
COPY = "Copy all the text on this page exactly as written, in its original language. Do not translate."
FIELDS = """This is a form about one person. Read the handwriting or print and answer in English, translating where needed.
Return only one JSON object with these keys: name, sex, age, place, date, marks, clothes, items, condition.
marks: every scar, tattoo, birthmark or other body mark, with the body part and left or right side.
items: things the person has with them.
Copy only what is on the page. If a value is not on the page write "NOT GIVEN". If it is there but you cannot read it write "UNREADABLE"."""
def load_one(gpu):
    """Full BF16 weights on a 20 GB+ GPU, otherwise 4-bit, which fits a free 16 GB T4. The image part always stays in 16-bit."""
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    kw = dict(revision=REVISION, trust_remote_code=True); big = torch.cuda.get_device_properties(gpu).total_memory > 19e9
    if big: more = dict(torch_dtype=torch.bfloat16)
    else: more = dict(torch_dtype=torch.float16, quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True, llm_int8_skip_modules=["vision_tower", "adapter", "lm_head"]))
    processor = AutoProcessor.from_pretrained(MODEL, **kw); model = AutoModelForImageTextToText.from_pretrained(MODEL, device_map={"": gpu}, **kw, **more).eval()
    def ask(image, prompt, limit):
        text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}], tokenize=False, add_generation_prompt=True)
        x = processor(text=text, images=[image], return_tensors="pt").to(model.device)
        with torch.inference_mode(): y = model.generate(**x, max_new_tokens=limit, do_sample=False)
        return processor.post_process_image_text_to_text(y[:, x["input_ids"].shape[1]:])[0].strip()
    ask.mode = "bf16" if big else "4bit"; return ask
class Patram:
    def __init__(self, readers=None):
        if readers is None:
            import torch
            if not torch.cuda.is_available(): raise SystemExit("Patram needs a GPU. Without one, run: python3 run_all.py --replay")
            readers = [load_one(i) for i in range(torch.cuda.device_count())]
        self.readers = readers; self.free = Queue(); [self.free.put(r) for r in readers]; self.mode = getattr(readers[0], "mode", "?"); print("Patram is ready on", len(readers), "GPU(s),", self.mode)
    def read(self, image, prompt=COPY, limit=1500):
        """One page, on whichever GPU is free. Safe to call from several people's requests at once."""
        r = self.free.get()
        try: return r(image, prompt, limit)
        finally: self.free.put(r)
    def read_many(self, pictures, file, prompt=COPY, limit=700):
        """pictures: name -> a function that opens the picture. Returns name -> text."""
        file = pathlib.Path(file); done = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}; q = Queue(); lock = Lock(); bad = []; start = time.time()
        for k in pictures:
            if k not in done: q.put(k)
        def work(ask):
            while True:
                try: k = q.get_nowait()
                except Empty: return
                t = time.time()
                try: a = dict(text=ask(pictures[k](), prompt, limit), seconds=round(time.time() - t, 1))
                except Exception as e: bad.append(f"{k}: {e!r}"[:200]); continue
                with lock:
                    done[k] = a; tmp = file.with_suffix(".tmp"); tmp.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(tmp, file)
                    if len(done) % 10 == 0: print(f"  {len(done)} of {len(pictures)} pages, {(time.time() - start) / 60:.1f} minutes", flush=True)
        with ThreadPoolExecutor(len(self.readers)) as ex: list(ex.map(work, self.readers))
        if bad: print("PAGES THAT FAILED, run again to retry:", bad)
        return {k: done[k]["text"] for k in pictures if k in done}
