# Pehchaan: copy first, then match

**Patram Innovision Hackathon, Track 2: Read, then retrieve.** Code, papers and results: https://github.com/moonylit/pehchaan

## Problem

Some hospital and shelter patients cannot say who they are, because of memory loss, injury, illness or deafness. Their family may already have filed a missing-person report, but on paper, in another town and often in another language. The two pages that belong together never meet. Pehchaan lets a nurse photograph the admission sheet and see which missing report it fits, with the words from both pages as proof. It only suggests. A police officer decides.

![](images/match.png)

*One of the 120 test papers and the report Pehchaan put first. Every person is invented.*

## Approach

1. **Read.** Patram 1.5 copies the page exactly, in its own language. It is not asked to translate or to fill in fields.
2. **Understand.** Our code turns the copy into facts (sex, age, body marks with part and side, clothes, belongings, condition) in English, Hindi and Bengali, and keeps the words each fact came from.
3. **Match.** Every report is scored. Rare marks count more, and conflicts count against: a tattoo with another word, the wrong side, a patient found before the person went missing.
4. **Answer.** It shows both pages with reasons for and against, or says there is no strong match. Questions in any of the three languages, or about any uploaded document, get a page and a quote, or "Not found". A quote from Patram is shown only if it is really on the page.

## How we tested

**Our test:** 120 invented papers in three languages, printed and handwriting-style: 40 patients and 80 reports, 30 of them look-alikes. Ten patients have no report. The matching code was frozen before the papers were drawn (its hashes are in the repository). **Public benchmark:** 60 real government form pages from BaFCo (ECCV 2026), half Bangla and half English. Patram ran in 4-bit on Kaggle's free T4 x2. `python3 run_all.py --replay` scores the saved text again in seconds, with no GPU and nothing to install, and a GitHub check repeats it on a clean machine.

## Results

| Same 120 pages | Right report first | In top 3 | Two languages, first | Sure but wrong |
|---|---|---|---|---|
| Patram copy + meaning search (e5-small) | 4 / 30 | 4 / 30 | | |
| Patram copy + word search (BM25) | 7 / 30 | 8 / 30 | 0 / 22 | |
| Tesseract 5 + our matcher | 9 / 30 | 12 / 30 | 9 / 22 | 0 of 1 |
| Patram fills English fields in one step + our matcher | 10 / 30 | 15 / 30 | 4 / 22 | 2 of 10 |
| **Patram copies, then our matcher** | **19 / 30** | **28 / 30** | **11 / 22** | **0 of 12** |
| Perfect copies + our matcher (upper limit) | 27 / 30 | 30 / 30 | 19 / 22 | 1 of 22 |

**The finding: ask Patram to copy, not to translate and fill in.** Every page has body marks. Asked for English fields in one step, Patram returned none for 36 of 39 Hindi pages and 23 of 35 Bengali pages, but lost none on the 46 English pages. Asked only to copy, the same model wrote 365 of 368 English, 268 of 312 Hindi and 165 of 280 Bengali values letter for letter. Copying first was right for 9 patients that one step got wrong, and never the other way round (exact sign test, p = 0.004). For 22 patients the two papers are in different languages. Word search finds none of those families, and copying first finds 11. When both papers are in English or Hindi, Pehchaan is right for 15 of 16, the same as with perfect reading.

**Public benchmark.** Patram kept 248 of 315 Bangla field names (79%), against 181 (57%) for Tesseract 5, and 267 of 317 English ones (84%), against 237 (75%). Better reading did not mean better page finding: our letter search cited the right page for 46 of 78 Bangla questions with Patram and 52 with Tesseract, and for 49 and 46 of 64 English ones. With the right page taken away, it said "Not found" for 75 of 78 and 56 of 64 (Patram).

**Speed and cost.** A short form takes 31.6 seconds on one T4 and a dense government form 106.6, so two T4s read 3.8 or 1.1 pages a minute. At $0.35 an hour for a T4 (list price, GPU only), 1,000 pages cost about $3 or $10. We ran only the 4-bit version, so what 4-bit costs in accuracy is not measured.

## What fails

- **It misses families.** For 12 of the 30 patients whose report was in the pile, it answered "no good match". The app now shows the closest reports even then, marked as weak.
- **Bengali is the weakest link.** Only 165 of 280 values are copied exactly, and with a Bengali paper in the pair the right report is first for 4 of 14 patients. Tesseract does better there, with 6. Patram's model card lists English and English-mixed pages only.
- **We improved Bengali after the test, so this is not a blind result.** A second reading that allows for misread letters puts the right report first for 7 of 14, and 10 of 14 with 13 more everyday words, three of which are also in the test papers. English and Hindi stay at 9 of 10 and 6 of 6, and still none of its 12 sure answers is wrong. All 30 patients: 22 and 25, against 19. Its limits were chosen on practice people.
- **Our own test is small and easier than real life.** The handwriting is drawn with fonts, and we wrote both the word lists and the test wording. Unfamiliar phrases will be missed.
- **Saying "Not found" costs answers.** Our first page search was right for only 41 of 78 and 17 of 64 questions with the page removed. We rebuilt it on separate practice pages, which fixed that but lost 10 right Bangla pages.
- **Asking Patram to look again hardly helped.** Shown the likely pages with a question, it said the answer was not there in 222 of 233 looks. The letter search finds 43 of 60 right pages with or without it.
- **Questions with many right pages** are answered with only some of them: 82 of 221 right pages. Only 1 of 83 cited pages was wrong.

## Next steps

Check the second Bengali reading on new papers. Test with real handwriting from volunteers writing invented details, compare 4-bit with the full weights, try other wordings for the second look, let a nurse correct a misread word before the search, and speak to hospital social workers and police about how a suggestion should reach them. No real patient or police record has been used.
