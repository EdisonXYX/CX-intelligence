# Playbooks — one recipe per question type

All playbooks operate on the canonical table produced by `scripts/load_sources.py`,
**one source at a time** — filter on `source` first, and if the user asked about
several sources, run the playbook once per source and present the results side by
side. Never join or blend sources.
Defaults referenced as `defaults.<name>` come from `config/data-sources.yaml`.
Method details (how to build a taxonomy, how to score sentiment, when a delta is
real) live in `methods.md` — playbooks tell you *what to do in what order*, methods
tell you *how*.

Contents
- P1 Rank themes
- P2 Theme trend (increasing / decreasing)
- P3 Emerging sentiment themes (past N days)
- P4 Sentiment over time (monthly / quarterly)
- P5 Summarize verbatims
- P6 Sales opportunities from call transcripts
- Primitives shared by all playbooks
- Adding a playbook (P7+)

---

## P1 — Rank themes  ("what are clients talking about?")

**Bucket:** Theme Extraction & Categorization
**Inputs:** source (one), date range (optional), `defaults.top_n_themes`
**Needs:** `verbatim`; benefits from `theme_seed`

1. Filter to scope and date range. Record the effective n per source.
2. Build or load the theme taxonomy — `methods.md §1`. If the source has a
   `theme_seed` (complaints REASON_CAT, transcripts Call_Reason), start from it and
   let verbatims *refine and split* those categories rather than inventing a parallel
   set. The bank already speaks that vocabulary.
3. Assign each record to one primary theme (and optional secondary). Records whose
   verbatim is empty get their `theme_seed` only and are flagged `theme_source=seed`.
4. Aggregate: volume, % of source corpus, top 2 values of each populated
   `seg__*` dimension, and — where present — negative-label rate and mean of any
   severity metric (`m__escalated`, `m__transfers`).
5. Rank by volume unless the user asks for severity; if they do, rank by a blended
   score and say what the blend is (`methods.md §4`).
6. Pull `defaults.quotes_per_theme` representative records per theme — pick the
   median-length verbatims, not the most dramatic.
7. Drop themes under `defaults.min_support` into an "Other / long tail" row with its
   combined count so the total still reconciles.

**Output:** `output-templates.md → T1 Ranked themes`

---

## P2 — Theme trend  ("what's increasing / decreasing?")

**Bucket:** Theme Extraction & Categorization
**Inputs:** current period, comparison period (default: same length immediately prior),
`defaults.min_delta_pct`, `defaults.min_support`
**Needs:** `verbatim`, `event_date` — a source without a date can't run P2; say so
and offer P1 for it instead

1. Run P1 on the union of both periods so the taxonomy is identical across them.
2. Split by period; count per theme per period; compute Δ absolute and Δ %.
3. Suppress or caveat where either period's count < `min_support` — small-base
   deltas are noise (`methods.md §3`).
4. Direction: ▲ if Δ% ≥ +`min_delta_pct`, ▼ if ≤ −`min_delta_pct`, → otherwise.
5. Sort by |Δ absolute| for a "what moved most" view, and separately by Δ% for a
   "what's accelerating" view — they surface different themes.
6. For the top movers, look at segment mix shift (did a product or channel drive it?)
   and quote two recent records.

**Output:** `T2 Theme trend`. Always state both windows explicitly.

---

## P3 — Emerging sentiment themes  ("what's new in the past N days and how do clients feel?")

**Bucket:** Sentiment Analysis
**Inputs:** lookback = `defaults.lookback_days` unless the user gives one; polarity
filter (default: negative)
**Needs:** `verbatim`, `event_date`; benefits from `sentiment_label`

"Emerged" has two meanings — report both, labelled:
- **New** — theme has ≥ `min_support` records in the window and < 20% of that in the
  equal-length prior window.
- **Newly significant** — theme existed but volume or negative-share crossed a
  threshold in the window (`min_delta_pct` on volume, or +10 pts on negative share).

1. Run P1 on window ∪ prior window.
2. Score sentiment per record — `methods.md §2`. On transcripts use
   `verbatim_customer_only`. Where `sentiment_label` exists, report agreement between
   label and scored sentiment; if agreement is poor, say so and prefer the label for
   the headline number.
3. Per theme: volume both windows, sentiment distribution, intensity, first-seen date
   in the window, trajectory across the window (split it in halves).
4. Classify New / Newly-significant / Stable; return only the first two unless the
   user wants all.
5. Quotes: 2–3 per emerging theme, most recent first.

**Output:** `T3 Emerging themes`. Never surface a theme with one record.

---

## P4 — Sentiment over time  ("is sentiment getting better or worse?")

**Bucket:** Sentiment Analysis
**Inputs:** grain = `defaults.time_grain` (month | quarter), date range, optional
drill-down (theme, any `seg__*`)
**Needs:** `verbatim` or `sentiment_label`, `event_date`

1. Score sentiment per record once (`methods.md §2`); cache it — P3 and P4 must use
   the same scores.
2. Bucket by `event_date` at the grain. Per bucket: n, mean score, % negative,
   % positive, and — if a `sentiment_label` exists — its negative rate as a second
   line so the reader can see whether text-inferred and labelled sentiment agree.
3. Mark buckets with n < `min_support` as low-confidence; plot them, don't interpret them.
4. Attribution: for each bucket, the top negative-driver theme and top positive-driver
   theme (by contribution to the bucket's score). For the biggest month-over-month
   move, name the theme(s) that explain most of it.
5. If a metric correlates with sentiment in this source (`m__days_to_resolve`,
   `m__hold_time_s`, `m__transfers`), report the correlation on the same grain — it's
   often the actionable part.
6. Chart-ready table first; narrative second. Hold the scoring method constant across
   the whole series — a method change mid-series is a fake trend.

**Output:** `T4 Sentiment time series`

---

## P5 — Summarize verbatims  ("what did clients actually say about X?")

**Bucket:** Summarization
**Inputs:** scope (client / segment / theme / source / date range), length target
(default: 150–250 words + key points)
**Needs:** `verbatim`

1. Filter to source and scope. If the scope is a single `customer_id`, gather that
   client's records *within this source* ordered by date.
2. Read every record in scope if ≤ 200; otherwise sample stratified by theme and
   read the sample plus every record from themes with < 10 records (so minority
   voices survive).
3. Draft: what clients raised (by theme, in proportion), how they said it (tone,
   intensity), what they asked for, what remained unresolved.
4. Every sentence that makes a claim points to ≥ 1 record ID; every quote carries
   source + date. Complaint DESCRIPTION is a staff narrative — attribute it as
   "complaint narrative", quote transcript client turns as client speech.
5. Preserve outliers. Summaries smooth; a single furious escalation is often the
   thing the reader most needs to see.

**Output:** `T5 Summary`

---

## P6 — Sales opportunities from call transcripts  ("where's the opportunity?")

**Bucket:** Opportunity & Action Identification — this is inference, not description.
**Inputs:** scope (client / segment / date range), product context if the user
supplies a catalogue
**Needs:** transcripts only — `verbatim_customer_only`

1. Filter to transcripts in scope. Exclude any call whose theme is a complaint,
   fraud, bereavement, hardship, or dispute unless the user explicitly asks for
   opportunities in those and accepts the review flag.
2. In each client turn, look for *stated* need signals: asks about a product,
   mentions a life event or goal ("buying a house", "starting a business", "saving
   for"), expresses a limitation of their current product, asks "do you have
   something that…". Ignore agent-suggested products the client didn't engage with.
3. Tag each signal:
   - **stated-need** — client asked for or described wanting the thing (quote it)
   - **possible-fit** — client described a situation a product addresses but did not
     ask (quote the situation; label the product suggestion as yours)
4. Do not derive signals from age band, province, or any demographic segment. Do not
   infer income, employment, health, family status, or immigration status.
5. Aggregate to the requested level (per client → list; per segment → counts of
   signal types by product area). Confidence = strength and specificity of the quote,
   not the size of the opportunity.
6. Always close with:
   > These signals are advisory and require human review. Each traces to a client
   > statement quoted above; none derives from demographic or inferred attributes.
   > Suitability, consent, and fair-treatment review is required before any client
   > contact.

   If the user pushes back ("just give me the leads"), explain once, keep the tags
   and the closing statement, and proceed.

**Output:** `T6 Opportunity signals`

---

## Primitives shared by all playbooks

- **source filter** — always first; exactly one source per playbook run
- **scope filter** — event_date ∈ [a,b], seg__x ∈ V, customer_id ∈ C (within source)
- **theme assign** — methods §1; produces `theme`, `theme_secondary`, `theme_source`
- **sentiment score** — methods §2; produces `sent_score`, `sent_bucket`, `sent_intensity`
- **period split** — assign `period` at a grain, or `window ∈ {current, prior}`
- **support gate** — anything with n < `min_support` is reported as low-confidence or
  rolled into "Other"
- **quote pull** — k records per group, median-length by default, most-recent for P3
- **reconcile** — every table's counts sum back to the effective n; say where the
  rest went (empty verbatim, no date, out of scope)

## Adding a playbook (P7+)

A new question almost always decomposes into the primitives above. To add one:

1. Write a section in this file with the same header fields: bucket, inputs and
   which `defaults.*` they use, needs (canonical fields — never raw columns), steps,
   output template.
2. If it needs a new default (a threshold, a window), add it to `defaults:` in the
   YAML rather than hard-coding it in the playbook.
3. If it needs a new canonical field, add the role to the YAML header comment and to
   `load_sources.py::normalize`, then map it per source. That is the *only* time
   code changes.
4. Add a row to the routing table in SKILL.md.
5. Add a template to `output-templates.md`.

Example: "Which products generate the most repeat complainers?" = scope filter →
group by `customer_id` → count → gate → group by `seg__product_category` → T1-style
table. No new fields, no code — just a section here and a routing row.
