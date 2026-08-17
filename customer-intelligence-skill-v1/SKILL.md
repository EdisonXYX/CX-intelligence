---
name: customer-intelligence
description: Analyze client feedback — complaints, call transcripts, and survey verbatims — to rank themes, detect themes that are rising or falling, surface emerging sentiment, trend sentiment monthly or quarterly, summarize what clients said, and identify sales opportunities from call conversations. Use this skill whenever the user asks what clients are complaining about, what's driving dissatisfaction, how sentiment is trending, wants a summary of feedback or verbatims, mentions complaints data, Verint or call transcripts, survey comments, CSAT/NPS verbatims, VOC (voice of customer), client themes, or wants to find cross-sell or sales signals in client conversations — even if they don't say "sentiment" or "theme". Also use it when the user hands you a complaints/transcript/survey export (CSV, XLSX) and asks any question about it.
---

# Customer Intelligence

Turns client feedback files into answers: what clients are talking about, how they
feel, how that is changing, and what they actually said — with every claim backed by
real records.

## Files in this skill

| File | What it is | When to open it |
|---|---|---|
| `config/data-sources.yaml` | Which columns in each input file mean what (id, date, text, category, segments…) plus default thresholds | To change an input field or a threshold. **The only file that knows column names.** |
| `scripts/load_sources.py` | Reads the input files using the YAML and writes one clean table + a data-quality summary | Every run, step 2 below |
| `references/playbooks.md` | Step-by-step recipe for each of the six question types | Every run, step 3 |
| `references/methods.md` | How to build themes, score sentiment, decide when a change is real | When a playbook points you to a section |
| `references/output-templates.md` | What each answer should look like | Step 4 |

Complaints, call transcripts and surveys are **independent inputs**. Analyze and
report each on its own; never join them on customer id or add their counts together.

## How to run

**1. Pick the playbook** that matches the question. Time words ("past 30 days",
"increasing", "monthly") mean the trend version.

| Question | Playbook |
|---|---|
| What are clients talking about / top issues / categorize | **P1** Rank themes |
| What is increasing or decreasing | **P2** Theme trend |
| What is new and how do clients feel about it | **P3** Emerging sentiment themes |
| Is sentiment getting better or worse (monthly / quarterly) | **P4** Sentiment over time |
| Summarize / what did clients say | **P5** Summarize verbatims |
| Where are the sales / cross-sell opportunities in calls | **P6** Sales opportunities |

Questions that combine two of these (e.g. "top themes and how sentiment is trending")
run two playbooks on the same loaded data. A question that fits none of them: see
"Adding a playbook" at the end of `playbooks.md`.

**2. Load the data.**

```bash
python scripts/load_sources.py --complaints <file> --transcripts <file> [--surveys <file>] --out canonical.csv
```

Read the summary it prints. It tells you, per source, how many rows there are, how
many have text and dates, and whether pre-coded categories or satisfaction labels
exist. Two flags matter:

- `WARNING: no event_date` → that source can't answer P2, P3 or P4. Say so.
- `configured column 'X' not found` → the file's column names don't match the YAML.
  Fix the YAML; don't work around it in analysis code.

**3. Follow the playbook** in `references/playbooks.md`. Filter to one source first.
Build the theme list once and reuse it for every playbook in the session so rankings,
trends and sentiment all refer to the same themes.

**4. Write the answer** using the matching template in `output-templates.md`.
Order is always: the finding → the numbers behind it → quotes with source, date and
record id → what was in scope and what was excluded → caveats.

## Rules that apply to every answer

- **Evidence.** Every theme, trend or signal carries record ids and quotes. State
  volumes and the comparison base. Anything under `min_support` (in the YAML) is
  labelled low-base or rolled into "Other" — three records are not a pattern.
- **Quotes.** Transcript CUSTOMER turns are client speech. Complaint DESCRIPTION is
  written by staff — call it "complaint narrative", not a client quote. Score
  sentiment on transcripts using client turns only.
- **Privacy.** No client identifiers in aggregate outputs. Redact card/account
  numbers, phone, email, addresses from quotes. Never infer or report protected
  attributes (health, ethnicity, religion, orientation, immigration status, financial
  hardship as a trait). Complaint data may have regulatory handling rules — flag if
  the user wants individual complaints surfaced externally.
- **Honesty about method.** Text-inferred sentiment is an estimate; when a labelled
  field exists, report agreement with it. Don't change the theme list or scoring
  method mid-series — that manufactures a trend.
- **P6 is different.** The other playbooks describe what the data says; P6 proposes
  what the bank should do about a specific client. Every signal must trace to a
  quoted client statement, be tagged *stated-need* or *possible-fit*, never derive
  from a demographic, and the answer must end with the review statement in the
  playbook.

## Changing things

- Input column renamed or new source → edit `config/data-sources.yaml` only.
- New threshold → `defaults:` block in the YAML.
- New question type → add a section to `playbooks.md` and a row to the table above.
