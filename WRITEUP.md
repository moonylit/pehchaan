# Pehchaan: copy first, then match

**Patram Innovision Hackathon, Track 2: Read, then retrieve.** Code and results: https://github.com/moonylit/pehchaan

## Problem

Some hospital and shelter patients cannot say who they are, because of memory loss, injury, illness or deafness. Their family may already have filed a missing-person report, but on paper, in another town and often in another language. The two pages that belong together never meet. Pehchaan lets a nurse photograph the admission sheet and see which missing report it fits, with the words from both pages as proof. It only suggests. A police officer decides.

## Approach

1. **Read.** Patram 1.5 copies the page exactly, in its own language. It is not asked to translate or to fill in fields.
2. **Understand.** Our code turns the copy into facts (sex, age, body marks with part and side, clothes, belongings, condition) in English, Hindi and Bengali, and keeps the words each fact came from.
3. **Match.** Every report is scored. Rare marks count more, and conflicts count against: a tattoo with another word, the wrong side, a patient found before the person went missing.
4. **Answer.** It shows both pages with reasons for and against, or says there is no strong match. Questions in any of the three languages get a page number and a quote, or "Not found".

## How we tested

**Our test:** 120 invented papers in three languages, printed and handwriting-style: 40 patients and 80 reports, 30 of them look-alikes. Ten patients have no report. We froze the matching code before drawing the papers (its hashes are in the repository). **Public benchmark:** 60 real government form pages from BaFCo (ECCV 2026), half Bangla and half English. Patram ran in 4-bit on Kaggle's free T4 x2. One command, `run_all.py`, produces every number.

## Results

| Same 120 pages | Right report first | In top 3 | Sure but wrong |
|---|---|---|---|
| Patram copy + meaning search (e5-small) | 4 / 30 | 4 / 30 | |
| Patram copy + word search (BM25) | 7 / 30 | 8 / 30 | |
| Tesseract 5 + our matcher | 9 / 30 | 12 / 30 | 0 of 1 |
| Patram fills English fields in one step + our matcher | 10 / 30 | 15 / 30 | 2 of 10 |
| **Patram copies, then our matcher** | **19 / 30** | **28 / 30** | **0 of 12** |
| Perfect copies + our matcher (upper limit) | 27 / 30 | 30 / 30 | 1 of 22 |

**The finding: ask Patram to copy, not to translate and fill in.** Every page has body marks. Asked for English fields in one step, Patram returned none for 36 of 39 Hindi pages and 23 of 35 Bengali pages, but lost none on the 46 English pages. Asked only to copy, the same model wrote 365 of 368 English, 268 of 312 Hindi and 165 of 280 Bengali values letter for letter. Much of the information was readable all along. It was lost when reading and translating were asked for together.

**Public benchmark (BaFCo).** Patram kept 248 of 315 Bangla field names (79%), against 181 (57%) for Tesseract 5, and 267 of 317 English ones (84%), against 237 (75%). Better reading did not mean better page finding: our letter search cited the right page for 46 of 78 Bangla questions with Patram and 52 with Tesseract, and for 49 and 46 of 64 English ones. With the right page taken away it said "Not found" for 75 of 78 and 56 of 64 (Patram).

## What fails

- **It misses families.** For 12 of the 30 patients whose report was in the pile, it answered "no good match". The app now shows the closest reports even then, marked as weak.
- **Bengali reading is the weakest link**, at 165 of 280 values exact. Patram's model card lists English and English-mixed pages only, so Hindi and Bengali are outside its stated range.
- **Our own test is easier than real life.** The handwriting is drawn with fonts, and we wrote both the word lists and the test wording. Unfamiliar phrases will be missed.
- **Saying "Not found" costs answers.** Our first page search was right for only 41 of 78 and 17 of 64 questions with the page removed. We rebuilt it on separate practice pages, which fixed that but lost 10 right Bangla pages.
- **Asking Patram to look again failed at first.** Shown the likely pages with a question, it refused almost every time: 2 of 60 usable answers. The app falls back to the letter search, which gets 43 of 60. "No match" for patients is also a small test, 9 of 10.
- **Questions with many right pages** are often answered with only some of them: every right page for 3 of 32 questions, at least one for 19. Only 1 of 83 cited pages was wrong.

## Next steps

Test with real handwriting from volunteers writing invented details, add more languages, let a nurse correct a misread word before the search, and speak to hospital social workers and police about how a suggestion should reach them. No real patient or police record has been used.
