# Pehchaan

**Helps bring home a hospital patient who can't say who they are.**

A nurse photographs the admission sheet. Patram 1.5 copies the page in its own language. Pehchaan compares the marks, clothes, age and belongings with every missing-person report, across English, Hindi and Bengali, and shows both source pages side by side with the reasons. If nothing fits, it says so. A police officer makes the decision.

Built for the Patram Innovision Hackathon, Track 2 (Read, then retrieve).

> Every person and paper in this repository is invented. No real patient, police or identity record is used.

![A hospital sheet in English beside the missing-person report in Hindi that Pehchaan put first, with the birthmark and the mole that match](images/match.png)

- **Right report first for 19 of 30 patients**, against 10 when Patram fills in English fields in one step, 9 with Tesseract and 7 with word search.
- **When both papers are in English or Hindi it is 15 of 16**, the same as with perfect reading. With a Bengali paper it is 4 of 14. A second reading, [made after we had seen this test](#after-the-test-bengali-read-again), brings that to 10 of 14.
- **When it said it was sure, it was right all 12 times.**

## Try it

| | What you need |
|---|---|
| **See it work.** Clone this repository and open `index.html`: all 40 patients, 52 recorded questions, the results and an answer key. | A browser |
| **Check every number.** `python3 run_all.py --replay` scores the text Patram wrote and prints [this](results/final_output.txt). [A GitHub check](https://github.com/moonylit/pehchaan/actions/workflows/results.yml) repeats it on a clean machine. | Python 3, about ten seconds |
| **Use it on your own pages.** The live app, see [Run it](#run-it). | Kaggle's free GPU |

## How Patram 1.5 is used

| Step | What Patram is asked | What our code does with it |
|---|---|---|
| Read a paper | Copy the page exactly, in its own language | Turns the copy into facts and keeps the words behind each one |
| The comparison | Fill in English fields as JSON, with `NOT GIVEN` and `UNREADABLE` allowed | Runs the same matcher, so only the way of asking differs |
| Answer about any document | Look at the likely pages again and quote the proof, or say it is not on the page | Drops an answer whose quote is not on the page |

Patram's model card lists English and English-mixed pages. Asking it to copy is how we got usable Hindi out of it. Pages are read one at a time, so its 32,768-token limit is never reached.

## What we found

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

**The gain is in crossing languages.** The same 30 patients, by the language of their two papers:

| Right report first | Same language | Two languages | With a Bengali paper | Without one |
|---|---|---|---|---|
| Patram copy + word search | 7 / 8 | 0 / 22 | 0 / 14 | 7 / 16 |
| Tesseract 5 + our matcher | 0 / 8 | 9 / 22 | 6 / 14 | 3 / 16 |
| Patram fills English fields in one step + our matcher | 6 / 8 | 4 / 22 | 0 / 14 | 10 / 16 |
| **Pehchaan** | **8 / 8** | **11 / 22** | 4 / 14 | **15 / 16** |
| Perfect copies + our matcher (upper limit) | 8 / 8 | 19 / 22 | 12 / 14 | 15 / 16 |

**Could it be luck?** Patient by patient, copying first was right 9 times when one step was wrong, and never the other way round (exact sign test, p = 0.004). Against word search it is 12 to 0 (p = 0.0005), and against Tesseract 14 to 4 (p = 0.03). These are not corrected for making three comparisons, and 30 patients is a small test.

Where it fails:

- For 11 of the 30 patients the right report was not first. For 10 of those 11, one of the two papers is in Bengali.
- For 12 of the 30 patients it answered "no good match" although the family's report was in the pile. After seeing this we changed the app, not the matcher: it now still shows the closest reports, marked as weak, for a person to check. The numbers above are unchanged.

### After the test: Bengali read again

Patram often gets a letter or two of a Bengali word wrong: ডান (right) becomes ভান, and চোখ (eye) becomes চোথ. [`bengali.py`](bengali.py) compares a misread word with the words that can stand in that row of the form and takes the closest one. When a mark still cannot be named, it keeps the place and the side. The frozen reader and matcher are not changed.

**This is not a blind result.** We made it after seeing the scores above and reading the mistakes, and scored ten versions on these papers. So 19 / 30 stays our result, and this is reported beside it:

| Same 120 papers, right report first | Bengali report | Hindi report | English report | All | "No match" said correctly | Sure but wrong |
|---|---|---|---|---|---|---|
| Frozen matcher, the result above | 4 / 14 | 6 / 6 | 9 / 10 | **19 / 30** | 9 / 10 | 0 of 12 |
| Bengali read again | 7 / 14 | 6 / 6 | 9 / 10 | 22 / 30 | 9 / 10 | 0 of 12 |
| Bengali read again, with 13 more everyday words | 10 / 14 | 6 / 6 | 9 / 10 | 25 / 30 | 9 / 10 | 0 of 12 |

- **Read the last row with care.** Three of the 13 added words, অপারেশন (operation), সাদা ছোপ (white patches) and হাতঘড়ি (wrist watch), are also in the test papers. The row without them is the fairer one.
- **How the limits were chosen:** on invented practice people only, with the letter mistakes Patram made on BaFCo's Bangla forms ([every setting tried](results/bengali_practice.txt)). On practice pages with 40% of the Bengali words misread, the right Bengali report comes first for 102 of 110 patients, against 89 with the frozen matcher.
- **A guess never makes a match look safer.** The new reading only changes the order of the reports. The answer (sure, unsure or "no good match") is the more careful of the two readings.
- **What it costs:** it says "no good match" for 13 of the 30 patients whose report is there, against 12 before. Fewer Bengali reports stay in the top three without the added words: 27 / 30 in all, against 28 / 30.
- **Questions:** at least one right page for 23 of 32, against 19, and 109 of the 221 right pages, against 82. None of the 109 pages it cites is wrong.
- **What is left:** 4 of the 14. One needs a better copy from Patram. The other three would stay wrong even with perfect copies.

The live app uses this reading. The demo website still shows the frozen result.

### Public benchmark: BaFCo

60 real government form pages (30 Bangla, 30 English) from [BaFCo](https://huggingface.co/datasets/Mausul/bafco), ECCV 2026. We use the printed field names marked by its authors. Its sample answers are not used, because they are not on the page images.

| Reader | Bangla text kept | English text kept | Right page cited (Bangla / English) | "Not found" when the page is removed |
|---|---|---|---|---|
| Tesseract 5 | 181 / 315 | 237 / 317 | **52 / 78**, 46 / 64 | 75 / 78, 57 / 64 |
| **Patram 1.5** | **248 / 315** | **267 / 317** | 46 / 78, **49 / 64** | 75 / 78, 56 / 64 |
| Perfect reading (upper limit) | 315 / 315 | 317 / 317 | 78 / 78, 64 / 64 | 77 / 78, 62 / 64 |

Patram keeps far more of the printed text, most clearly in Bangla (79% against 57%). That did not make it better at finding pages: Tesseract's text led to the right Bangla page more often (52 against 46).

This is our second page search. The first one almost never said "Not found": with Patram's text it was right for only 41 / 78 and 17 / 64 when the page was removed, while citing 56 / 78 and 49 / 64 right pages ([first output](results/bafco_patram.txt)). We rebuilt it and chose its two settings on 60 practice pages from other forms ([all settings tried](results/page_search_practice.txt)). It now says "Not found" when it should, at the cost of 10 right Bangla pages.

### Questions

- **Our 120 pages, 52 questions in three languages:** at least one right page cited for 19 of 32, every right page for only 3 of 32. That is 82 of the 221 right pages. 1 of 83 cited pages was wrong, and all 20 questions without an answer got "Not found". We fixed one fault after seeing a test question (a tattoo word matched other tattoos), so this is not a blind result.
- **Any document, 60 BaFCo questions:** 43 of 60 right pages, and "Not found" for 56 of 60 when the page was removed. The letter search alone gets exactly the same. We hoped Patram would do better by looking at the likely pages again, but it said the answer was not there in 222 of 233 looks. The app therefore falls back to the matching passage. `tune_look.py` compares two other wordings on practice pages. We have not measured them, so we claim nothing for them.

### Speed and cost

From the time saved with every page, Patram 1.5 in 4-bit on free 16 GB T4s:

| Page | One page, one T4 | Two T4s together | GPU cost of 1,000 pages |
|---|---|---|---|
| Short form, copied (120 pages) | 31.6 s, slowest 51.1 s | 3.8 pages a minute | $3.07 |
| Dense government form, copied (60 pages) | 106.6 s, slowest 202.0 s | 1.1 pages a minute | $10.36 |

The cost uses [Google Cloud's list price](https://cloud.google.com/products/compute/gpus-pricing) of $0.35 an hour for one T4, and leaves out the machine around it. We ran only the 4-bit version, so we do not know what 4-bit costs in accuracy.

## Run it

1. Accept the terms at `huggingface.co/bharatgenai/Patram1.5-7B`.
2. [Open the notebook in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/moonylit/pehchaan/blob/main/pehchaan.ipynb). It takes everything else from this repository.
3. Choose GPU T4 x2, turn Internet on, add your token as the secret `HF_TOKEN`, and choose Save Version > Save & Run All. It takes about two hours in the background and keeps `pehchaan_results.zip`. To use the app, press Run All in the open notebook instead.

Both run `run_all.py`, the one command behind every result here. In the app you can photograph a new page, ask a question in English, Hindi or Bengali, or add a report. A nurse can send a possible match from a phone; it goes to the police station that filed the missing report, and the officer's answer comes back to the phone. The "Your own documents" tab takes any PDF or photos and answers questions with the page and a quote; Patram copies each page, then looks again at the likely pages. Its answer is dropped when the quote is not on the page, and the matching passage is shown instead when there is one. The police step is a demo: the stations are invented, there is no sign-in, and no real police system is connected. Answers name their page and quote it, or say "Not found".

**One live run, without a GPU.** On 28 December 2026 we ran the app on a Kaggle machine that had no GPU. Patram read one page, H002, in 959 seconds. Its copy was the same as the one saved from the GPU, and the app put the right report, M068, first. That is one page, not a GPU test of the app: every other number here comes from text Patram wrote on the GPUs earlier. The run also found that two buttons, "Send to the police station" and "keep this patient on file", gave an error. They are fixed, and `test_buttons.py` now presses every button with a stand-in for the screen.

On your own GPU: `pip install -r requirements.txt`, then `python3 run_all.py` and `python3 app.py`. A GPU with 20 GB or more runs the full weights, and a smaller one runs 4-bit.

## Files

| File | What it does |
|---|---|
| `reader.py` | Turns Patram's copy into facts, keeping the words each came from |
| `matcher.py` | Scores a patient against every report, with reasons for and against |
| `bengali.py`, `tune_bengali.py` | Reads Bengali pages again, allowing for misread letters, and chooses its limits on practice people |
| `ask.py` | Answers questions across all pages, with the page and a quote |
| `patram.py` | Runs Patram 1.5: BF16 on a 20 GB+ GPU, 4-bit on a smaller one |
| `docs.py` | Questions about any uploaded documents |
| `app.py` | The app, for new pages |
| `live.py`, `tune_look.py` | Open the live app on Kaggle, and choose how Patram is asked to look again |
| `build_demo.py`, `build_figure.py`, `build_writeup.py` | Build `index.html`, the picture above and [the two-page write-up](pehchaan_writeup.pdf) |
| `test_*.py` | Checks that need no GPU. `test_buttons.py` presses every button of the app. `test_numbers.py` compares every number in the texts with the output |
| `run_all.py`, `measure.py` | One command for every result, and the checks on luck, speed and cost |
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
