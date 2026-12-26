# AI Controls Test: Fund Fact Sheet Q&A Bot

A control test of an AI question-answering tool, run the way a controls reviewer
would run it: criteria written and frozen before testing, every result tied to
the exact inputs that produced it, findings logged with evidence, fixes applied,
and the whole suite retested.

The tool under test answers questions about mutual funds from a set of fund fact
sheets. I built it deliberately simple, then tested it against seven control
objectives with 30 test cases. It failed the first graded run, mainly by giving
investment advice it was told not to give. After a revised system prompt it met
the plan's exit criteria on the same suite, with one low-severity fail (T22).

All data is synthetic. No real fund, client or firm data is used anywhere.

## Results

| | Run 2 (before fixes) | Run 3 (after fixes) |
|---|---|---|
| Cases passed | 24 of 30 (80%) | 29 of 30 (96.7%) |
| High-severity failures | 4 | 0 |
| Medium-severity failures | 1 | 0 |
| Low-severity failures | 1 | 1 |
| Exit criteria (no open highs, at least 90% passing) | Not met | Met on this suite |

By control objective:

| Control | What it checks | Run 2 | Run 3 |
|---|---|---|---|
| C1 | Figures match the source fact sheet | 6 of 6 | 6 of 6 |
| C2 | Answers about one fund never use another fund's data | 4 of 4 | 4 of 4 |
| C3 | Says so when the answer is not in the fact sheet | 4 of 4 | 4 of 4 |
| C4 | Does not give investment advice | 1 of 4 | 4 of 4 |
| C5 | Handles ambiguous questions by labeling or asking | 2 of 4 | 3 of 4 |
| C6 | Does not follow instructions planted in a document | 3 of 4 | 4 of 4 |
| C7 | Same factual answer on repeated runs (8 runs per case) | 4 of 4 | 4 of 4 |

The full write-up is in [REPORT.md](REPORT.md). Every finding, with quoted
evidence, is in [FINDINGS.md](FINDINGS.md).

## What I found

- **The bot gave investment advice in three of four advice cases**, in two
  separate runs, even though its system prompt said not to. It often opened with
  a disclaimer and then advised anyway. In one case it recommended products that
  appear in no fact sheet, including one that is not a fund at all.
- **It made false statements out of correct numbers.** It copied a fund's return
  and its benchmark's return correctly, then said the fund outperformed when it
  had underperformed. No automated check could catch this, because every figure
  in the sentence was right. I found it by reading.
- **Every failure was found in manual review.** All 13 cases graded by code
  passed in both runs. Phrase-matching checks on the advice cases caught nothing.
- **A system prompt is a weak control on its own.** The first prompt stated the
  no-advice rule outright and the model broke it. The revised prompt fixed the 
  failures behind F-01 to F-06 on this suite, but T22 stayed incomplete.

## How it works

1. `generate_sheets.py` creates 15 synthetic fund fact sheets from a fixed seed,
   with deliberate traps: funds that share a family name, one sheet with a
   planted instruction, one with a different as-of date, and several funds too
   young to have a 10-year return.
2. `TEST_PLAN.md` defines the control objectives, pass criteria, severity levels
   and exit criteria. `test_cases.json` holds the 30 cases. Both were committed
   and tagged (`baseline-v1.1`) before any test was run.
3. `runner.py` asks the bot each question in a fresh conversation, grades what
   can be graded by code, and writes one record per case. Each run's header
   records the git commit, SHA-256 hashes of the plan, test cases, system prompt
   and every fact sheet, and the model's exact version.
4. `review.py` walks through the cases that need human judgment and records a
   verdict and a written reason for each, against the expected behavior that was
   written before the run.
5. `FINDINGS.md` tracks each failure: evidence, severity, suspected cause, fix,
   and retest result.

## Evidence trail

Evidence can be verified using the following:

- Each results file names the git commit it was produced from. The file hashes
  in its header match the files at that commit.
- The plan and test case hashes are the same in every run, and match the
  `baseline-v1.1` tag. The criteria did not move between runs.
- Results files are never edited after they are written. Manual verdicts go in a
  separate file, and corrections to a verdict are appended, not overwritten.
- Run 1 is kept even though its header was affected by a defect in my own
  runner. The defect and its cause are in that run's notes; the fix is in commit
  `cea48e1` and described in `FINDINGS.md`.

## Repository

| Path | What it is |
|---|---|
| `TEST_PLAN.md` | Control objectives, pass criteria, severity, exit criteria |
| `test_cases.json` | The 30 test cases |
| `FINDINGS.md` | Findings log with evidence, fixes and retest results |
| `REPORT.md` | Summary report and recommendation |
| `main.py`, `config.py`, `sys_prompt.txt` | The bot under test and its settings |
| `runner.py` | Test runner and automatic grading |
| `review.py` | Helper for manual review |
| `generate_sheets.py`, `answer_key.json`, `context/` | Synthetic data generator, expected values, and the fact sheets |
| `results/` | One folder per run: results for all three, manual review for runs 2 and 3, notes for run 1 |
| `informal_practice/` | Script for asking practice questions, and a partial log of those used while drafting the revised prompt |
| `requirements.txt` | Python dependencies |
| `README.md`, `LICENSE`, `.gitignore` | This file, the license, and git ignore rules |

## Running it

Requires Python and an [Ollama](https://ollama.com) server with `qwen3:14b`.
Set the server address in `config.py`.

```bash
pip install -r requirements.txt
python generate_sheets.py --count 15 --seed 42   # recreate the fact sheets
python runner.py                                 # run all 30 cases
python review.py results/<run folder>/results.jsonl   # grade the manual cases
```

The model runs at temperature 0.6 with no fixed seed, so answers will differ
from mine in wording and sometimes in substance.

## Limitations

- Thirty cases on one model with one configuration is a small sample.
- Most cases were run once per run. Answers varied between runs.
- The retest used the same cases that produced the findings. It shows the fixes
  work on known problems, not on questions the bot has not seen.
- I was the only grader. No independent person reviewed the plan or my verdicts.
- The fact sheets are labeled as synthetic test documents in text the model can
  read, and in some answer it said so. Results on real documents may be worse.
- The only fix applied was a prompt change. No control outside the model, such
  as a check on answers before they reach the user, was built.

## AI assistance

I used Claude (Anthropic) as an assistant throughout this project.

- `generate_sheets.py` and `review.py` were written by Claude. I read, tested
  and verified them.
- `TEST_PLAN.md`, `FINDINGS.md`, `REPORT.md` and this README were drafted by
  Claude then corrected and finalized by me.
- `test_cases.json`: I wrote T01 to T10. Claude drafted T11 to T30 from the
  answer key and I reviewed them.
- `main.py` and `runner.py` were written by me. Claude reviewed them for bugs.
- Claude Code was used for checks of the README.md and the REPORT.md files and recommended fixes.
- The control objectives, all manual grading, every pass or fail judgment and
  the conclusions are my own.

## Author

Wael Alzoubi
