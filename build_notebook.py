import base64, json, pathlib
from cases import CASES
R = pathlib.Path(__file__).parent
img = {c["id"]: base64.b64encode((R/"papers"/f"{c['id']}.jpg").read_bytes()).decode() for c in CASES}
def md(s): return dict(cell_type="markdown", metadata={}, source=s)
def code(s): return dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s)
cells = [
md("# Pehchaan, test 1: can Patram 1.5 read these papers?\nTen invented papers: five hospital sheets and five missing-person reports. No real person is in here.\n\n**Before you run it**\n1. Open huggingface.co/bharatgenai/Patram1.5-7B, sign in and accept the terms.\n2. In Kaggle, set Accelerator to **GPU T4 x2** and Internet to **On**.\n3. Add-ons > Secrets: add your Hugging Face token under the name **HF_TOKEN**.\n4. Press **Run All**. At the end, copy the results table."),
code("!pip install -q transformers==4.57.6 accelerate einops bitsandbytes"),
code("import base64, io, json, time\nfrom PIL import Image\nCASES = " + repr(CASES) + "\nIMAGES = " + json.dumps(img) + "\npapers = {k: Image.open(io.BytesIO(base64.b64decode(v))).convert('RGB') for k, v in IMAGES.items()}\nprint(len(papers), 'papers ready')"),
code((R/"score.py").read_text(encoding="utf-8")),
code('''import os, torch
from kaggle_secrets import UserSecretsClient
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
MODEL = "bharatgenai/Patram1.5-7B"
processor = AutoProcessor.from_pretrained(MODEL, trust_remote_code=True)
# 4-bit fits one free T4. The image part must stay in float16.
quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16,
                           bnb_4bit_use_double_quant=True, llm_int8_skip_modules=["vision_tower", "adapter", "lm_head"])
model = AutoModelForImageTextToText.from_pretrained(MODEL, trust_remote_code=True, quantization_config=quant,
                                                    torch_dtype=torch.float16, device_map={"": 0}).eval()
def ask(image, prompt, limit=500):
    text = processor.tokenizer.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}],
                                                   tokenize=False, add_generation_prompt=True)
    x = processor(text=text, images=[image], return_tensors="pt").to(model.device)
    with torch.inference_mode():
        y = model.generate(**x, max_new_tokens=limit, do_sample=False)
    return processor.post_process_image_text_to_text(y[:, x["input_ids"].shape[1]:])[0].strip()
print("Patram is ready")'''),
code('''FIELDS_PROMPT = """This is a form about one person. Read the handwriting or print and answer in English, translating where needed.
Return only one JSON object with these keys: name, sex, age, place, date, marks, clothes, items.
marks: every scar, tattoo, birthmark or other body mark, with the body part and left or right side.
items: things the person has with them.
Copy only what is on the page. If a value is not on the page write "NOT GIVEN". If it is there but you cannot read it write "UNREADABLE"."""
COPY_PROMPT = "Copy all the text on this page exactly as written, in its original language. Do not translate."
answers, copies = {}, {}
for c in CASES:
    t = time.time(); answers[c["id"]] = ask(papers[c["id"]], FIELDS_PROMPT); copies[c["id"]] = ask(papers[c["id"]], COPY_PROMPT, 700)
    print(c["id"], round(time.time() - t), "seconds")'''),
code('''totals = table(CASES, answers)
json.dump(dict(model=MODEL, mode="4bit", answers=answers, copies=copies, totals=totals), open("results.json", "w"), ensure_ascii=False, indent=1)
print("\\n===== PATRAM'S ANSWERS =====")
for c in CASES: print("\\n---", c["id"], c["lang"]); print(answers[c["id"]]); print("[copy]", copies[c["id"]])'''),
]
nb = dict(cells=[dict(c, id=f"c{i}") for i, c in enumerate(cells)], metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python"), language_info=dict(name="python")), nbformat=4, nbformat_minor=5)
(R/"pehchaan_test1.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
