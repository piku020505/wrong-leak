# The wrong leak

[![A garden hose coiled into the 6 of Q6 with one small drip, while another hose bursts beside it](images/cover-2027.jpg)](https://wrong-leak.vercel.app)

![Share of new learners who start practising, with the July 2019 drop](images/screenshot.png)

**Live:** https://wrong-leak.vercel.app

Santa, a Korean test-prep app, loses about a fifth of its new learners at question 6 of the placement test. I followed 297,915 learners through 131 million logged actions to see if that is the exit to fix. I'd work on a later step instead.

- In October 2018 the share stopping at question 6 went from 5.2% to 20.4%. The share who started practising stayed flat (35.3% to 36.2%).
- On 3 July 2019 the share who started practising within a day began to fall, from 25% on 2 July to 6% on 7 July. It settled about 4 points lower than before.
- Four new payment items were first bought that same day. Payments were at their highest, so a revenue chart would have hidden the problem.
- Starts also fell around 21 June, but sign-ups more than doubled that week and the number of people starting doubled with them. That looks like a campaign bringing in different people.

The [full report](https://wrong-leak.vercel.app/report.html) has an explorer where you can compare any two periods on five measures.

**What I would do:** leave question 6 alone, test sending new learners straight into a first question, and add an alert on daily starts. The one-page version is in [MEMO.md](MEMO.md).

## Run it

1. Download the 20 KT4 parquet files from [mgor/EDNet](https://huggingface.co/datasets/mgor/EDNet) (about 1.8 GB). The original is [riiid/ednet](https://github.com/riiid/ednet).
2. Run the four files in `sql/` in order with DuckDB. Replace `{path}` in `00_load.sql` with your folder.
3. `python src/analyse.py ednet.duckdb`, then `src/page_data.py` and `src/build_page.py`.

`outputs/daily.csv` has daily totals, so you can check the charts without the download.

## Limits

I can't see the app's release notes, so the cause of the July drop is a guess from timing. These are before and after comparisons, not an experiment. The publisher shifted all dates by a fixed amount.

Data: EdNet-KT4 by Riiid, CC BY-NC 4.0. Raw data is not included here.
