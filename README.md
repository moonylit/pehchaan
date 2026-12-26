# Pehchaan

**Helps bring home a hospital patient who can't say who they are.**

A nurse photographs the admission sheet. Patram 1.5 copies the page in its own language. Pehchaan compares the marks, clothes, age and belongings with every missing-person report, across English, Hindi and Bengali, and shows both source pages side by side with the reasons. If nothing fits, it says so. A police officer makes the decision.

Built for the Patram Innovision Hackathon, Track 2 (Read, then retrieve).

> Every person and paper in this repository is invented. No real patient, police or identity record is used.

## What we have found so far

Test 1, ten papers, Patram 1.5 in 4-bit on a free Kaggle T4 ([full output](results/test1_patram_output.txt)):

- Asked to read a page and fill in English fields **in one step**, Patram returned complete body marks on 5 of 10 papers. On two Hindi pages it answered `NOT GIVEN` for marks that are clearly there.
- Asked only to **copy** the same pages, it wrote those same marks out in Hindi.

So Pehchaan copies first and works out the fields afterwards. These ten papers were also used to fix bugs, so they are not a result for the matcher.

### Test 2: 120 new papers

40 patients and 80 missing reports, 30 of them look-alikes. 10 patients have no report at all. The matching code was frozen before the papers were drawn ([hashes](results/frozen_before_test2.txt)). Patram 1.5 in 4-bit on Kaggle's free T4 x2 ([full output](results/test2_patram_output.txt)).

| Reading and search, same 120 pages | Right report first | In top 3 | Said "no match" correctly | Sure but wrong |
|---|---|---|---|---|
| Patram copy + meaning search (multilingual-e5-small) | 4 / 30 | 4 / 30 | never says it | |
| Patram copy + word search (BM25) | 7 / 30 | 8 / 30 | never says it | |
| Tesseract 5 + our matcher | 9 / 30 | 12 / 30 | 9 / 10 | 0 of 1 |
| Patram fills English fields in one step + our matcher | 10 / 30 | 15 / 30 | 10 / 10 | 2 of 10 |
| **Pehchaan: Patram copies, then our matcher** | **19 / 30** | **28 / 30** | 9 / 10 | **0 of 12** |
| Perfect copies + our matcher (upper limit) | 27 / 30 | 30 / 30 | 7 / 10 | 1 of 22 |

**Ask Patram to copy, not to translate and fill in.** Asked for English fields in one step, it returned no body marks for 36 of 39 Hindi pages and 23 of 35 Bengali pages, though every page has them, and for none of the 46 English pages. Asked only to copy, it wrote 268 of 312 Hindi values and 165 of 280 Bengali values exactly right. The same model on the same pages then finds nearly twice as many families.

Where it fails:

- For 11 of the 30 patients the right report was not first. With perfect copies the same matcher gets 27 right, so most of that gap comes from reading errors, mainly in Bengali and Hindi.
- For 12 of the 30 patients it answered "no good match" although the family's report was in the pile. After seeing this we changed the app, not the matcher: it now still shows the closest reports, marked as weak, for a person to check. The numbers above are unchanged.

### Public benchmark: BaFCo

60 real government form pages (30 Bangla, 30 English) from [BaFCo](https://huggingface.co/datasets/Mausul/bafco), ECCV 2026. We use the printed field names marked by its authors. Its sample answers are not used, because they are not on the page images.

| Reader | Bangla text kept | English text kept | Right page cited (Bangla / English) | "Not found" when the page is removed |
|---|---|---|---|---|
| Tesseract 5 | 181 / 315 | 237 / 317 | 56 / 78, 49 / 64 | 38 / 78, 21 / 64 |
| **Patram 1.5** | **248 / 315** | **267 / 317** | 56 / 78, 49 / 64 | 41 / 78, 17 / 64 |
| Perfect reading (upper limit) | 315 / 315 | 317 / 317 | 76 / 78, 63 / 64 | 64 / 78, 47 / 64 |

Patram keeps far more of the printed text, most clearly in Bangla (79% against 57%). That did not help our letter search: both readers led it to the right page equally often ([full output](results/bafco_patram.txt)).

The "not found" test is weak on this benchmark: even a perfect reading passes only 64 / 78 and 47 / 64, because many forms ask for nearly the same things.

## Run it

1. Accept the terms at `huggingface.co/bharatgenai/Patram1.5-7B`.
2. [Open the notebook in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/moonylit/pehchaan/blob/main/pehchaan.ipynb). It takes everything else from this repository.
3. Choose GPU T4 x2, turn Internet on, add your token as the secret `HF_TOKEN`, and choose Save Version > Save & Run All. It takes about two hours in the background and keeps `pehchaan_results.zip`. To use the app, press Run All in the open notebook instead.

Both run `run_all.py`, the one command behind every result here. In the app you can photograph a new page, ask a question in English, Hindi or Bengali, or add a report. A nurse can send a possible match from a phone; it goes to the police station that filed the missing report, and the officer's answer comes back to the phone. The "Your own documents" tab takes any PDF or photos and answers questions with the page and a quote; Patram copies each page, then looks again at the likely pages, and an answer is dropped when its quote is not on the page. We have not measured this tab yet. The police step is a demo: the stations are invented, there is no sign-in, and no real police system is connected. Answers name their page and quote it, or say "Not found".

On your own GPU: `pip install -r requirements.txt`, then `python3 run_all.py` and `python3 app.py`.

## Files

| File | What it does |
|---|---|
| `reader.py` | Turns Patram's copy into facts, keeping the words each came from |
| `matcher.py` | Scores a patient against every report, with reasons for and against |
| `ask.py` | Answers questions across all pages, with the page and a quote |
| `patram.py` | Runs Patram 1.5: BF16 on a 20 GB+ GPU, 4-bit on a smaller one |
| `docs.py` | Questions about any uploaded documents |
| `app.py` | The app, for new pages |
| `open_app.py` | Opens the newest app in a session where Patram is already loaded |
| `test_*.py` | Checks that need no GPU |
| `run_all.py` | One command for every result |
| `bafco.py` | The public benchmark |
| `evaluate.py` | Scoring and the word-search comparison |
| `people.py`, `make_test2.py` | Invent the people and draw the papers |
| `tune.py`, `try_dev.py` | Practice set, used to choose the limits |

## Limits

- The handwriting is drawn with fonts. Real handwriting will be harder.
- The word lists cover English, Hindi and Bengali, and we wrote both the lists and the test wording.
- If the family has never filed a report, there is nothing to match. The app can keep the patient on file and checks them again whenever a report is added.
- It can suggest the wrong family, so it must never contact one directly.

## Licence

Code: Apache 2.0. BaFCo pictures are CC BY-NC 4.0 and are downloaded, not stored here. Fonts: SIL Open Font License, from Google Fonts.
