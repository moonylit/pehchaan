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

Test 2 has 40 patients and 80 reports, 30 of them look-alikes, and 10 patients with no report at all. The matching code was frozen before the papers were drawn ([hashes](results/frozen_before_test2.txt)).

| Reader and search, same 120 pages | Right report first | In top 3 | Said "no match" correctly |
|---|---|---|---|
| Tesseract 5 + word search | 5 / 30 | 8 / 30 | never says it |
| Tesseract 5 + our matcher | 9 / 30 | 12 / 30 | 9 / 10 |
| Patram 1.5 + our matcher | *not run yet* | | |
| Perfect copies + our matcher (upper limit) | 27 / 30 | 30 / 30 | 7 / 10 |

A public benchmark is still to be added.

## Run it

1. Accept the terms at `huggingface.co/bharatgenai/Patram1.5-7B`.
2. [Open the test notebook in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/moonylit/pehchaan/blob/main/pehchaan_test2.ipynb). It takes the papers from this repository.
3. Choose GPU T4 x2, turn Internet on, add your token as the secret `HF_TOKEN`, and press Run All.

Without a GPU: `python3 run_tesseract.py` repeats the Tesseract rows, `python3 try_test1.py` replays the matcher on Patram's saved output, and `python3 build_demo.py test1` rebuilds the demo page `pehchaan_demo.html`.

## Files

| File | What it does |
|---|---|
| `reader.py` | Turns Patram's copy into facts, keeping the words each came from |
| `matcher.py` | Scores a patient against every report, with reasons for and against |
| `evaluate.py` | Scoring and the word-search comparison |
| `people.py`, `make_test2.py` | Invent the people and draw the papers |
| `tune.py`, `try_dev.py` | Practice set, used to choose the limits |

## Limits

- The handwriting is drawn with fonts. Real handwriting will be harder.
- The word lists cover English, Hindi and Bengali, and we wrote both the lists and the test wording.
- It can suggest the wrong family, so it must never contact one directly.

## Licence

Code: Apache 2.0. Fonts: SIL Open Font License, from Google Fonts.
