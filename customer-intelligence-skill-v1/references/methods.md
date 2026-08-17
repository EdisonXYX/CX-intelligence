# Methods — how the analytical steps are actually done

Referenced by section number from `playbooks.md`.

- §1 Theme taxonomy
- §2 Sentiment scoring
- §3 When is a change real
- §4 Ranking by severity
- §5 Source independence and the unit of analysis
- §6 Working at scale

---

## §1 Theme taxonomy

**Goal:** one stable set of theme labels that every playbook shares.

**Seeded approach (default when `theme_seed` exists).** Complaints carry REASON_CAT
/ REASON / CSE_CATEGORY; transcripts carry multi-valued Call_Reason. These are the
bank's own vocabulary and are already familiar to the reader, so start there:

1. Take the seed categories as the level-1 theme list.
2. Read a stratified sample of verbatims per seed category (30–50 each, or all if
   fewer). Where a category is a grab-bag ("Other", "Digital or Technology"), split it
   into sub-themes that the verbatims actually support. Where two seed categories are
   the same complaint in different words, note the alias but keep both labels for
   reconciliation with the bank's own reporting.
3. Assign every record: seed category → refined sub-theme by reading the verbatim.
   Records with an empty verbatim keep the seed only (`theme_source = seed`);
   records whose verbatim clearly contradicts the seed get re-assigned and flagged
   (`theme_source = verbatim_override`). Report the override rate — a high one means
   the pre-coding is unreliable, which is a finding in itself.
4. Multi-valued seeds (Call_Reason `a;b`): first value is primary unless the verbatim
   makes another dominant.

**Emergent approach (surveys, or when the user asks to ignore pre-coding).** Read a
sample of 200–400 verbatims, draft 8–15 candidate themes with one-line definitions,
assign the sample, merge/split until every theme has clear boundaries and < 10% of
records are "unclear", then assign the corpus.

**Either way, persist the taxonomy** for the session (a small table: theme,
definition, parent seed, example IDs) and reuse it for every subsequent playbook.
Version it if the user changes it — a trend computed against taxonomy v1 and v2 is
not a trend.

**Naming.** Use the bank's label where one exists. For refined sub-themes, name the
*problem*, not the product: "Card declined abroad", not "Credit card issue".

## §2 Sentiment scoring

**Scale:** continuous −1…+1 (`defaults.sentiment_scale`), bucketed as
negative < −0.2 ≤ neutral ≤ +0.2 < positive. Add **intensity** (low / med / high)
separately — a mild negative and a furious negative both score < −0.2 and the reader
needs to tell them apart.

**What is scored:**
- Complaints: `verbatim` (staff narrative — sentiment here reflects the *situation*
  described more than the client's expressed emotion; say so).
- Transcripts: `verbatim_customer_only`. Agent turns are trained to sound calm and
  apologetic and will drag every call toward neutral. Never score the full transcript.
- Surveys: `verbatim`; when a numeric score is configured, that is the ground truth.

**Calibration.** Where `sentiment_label` exists (complaints ISC, survey score
buckets), compute agreement between text-inferred bucket and label on the scored
set. Report it once per session. If agreement < 70%, headline numbers use the label
and text-inferred sentiment is used only for *within-label* nuance and for the
sources that lack a label.

**Per-record fields produced:** `sent_score`, `sent_bucket`, `sent_intensity`,
`sent_drivers` (1–3 short phrases from the text that justify the score).

**Consistency.** Score every record once and cache. P3 and P4 must read the same
scores; if a P4 trend and a P3 emerging list disagree, the user loses trust in both.

## §3 When is a change real

- Both periods need n ≥ `min_support` for the theme; otherwise report the numbers
  with a *low-base* flag and don't call direction.
- Direction is called only when |Δ%| ≥ `min_delta_pct`.
- Sanity-check against total volume: if all themes rose 20% because the corpus rose
  20%, that's a volume story, not a theme story — report shares as well as counts.
- For sentiment series, treat a single-bucket spike as an anomaly to explain, not a
  trend to announce; two consecutive buckets in the same direction is the minimum.
- If the user wants a significance test, a two-proportion z-test on share (theme
  share of corpus, or negative share) is adequate and explainable. Don't reach for
  anything fancier unless asked.

## §4 Ranking by severity

Volume is the default rank. When the user asks for severity or "what matters most":

`severity = z(volume) + z(negative_share) + z(escalation_rate or transfers) + z(bank_error_rate)`

using whichever of those metrics the source has (the profile JSON tells you). State
the components in the output. Don't invent weights beyond equal-weight z-scores
unless the user gives you a business rule.

## §5 Source independence and the unit of analysis

Complaints, transcripts and surveys are independent inputs (`allow_cross_source_join:
false` in the YAML). Every playbook runs on one source at a time. When the user asks
about more than one, run each separately and present them side by side with their
own n, taxonomy and caveats — a theme called the same thing in two sources is two
findings, not one. Never join on `customer_id` across sources and never sum counts
across sources; the record definitions differ (a complaint case ≠ a call ≠ a survey
response) so a combined number has no unit.

Default unit of analysis is the **interaction** (one complaint, one call, one survey
response). Switch to **client** only when the question is about clients ("how many
clients", "repeat complainers", "this client's history"), and say which unit the
numbers are in — 500 complaints from 120 clients is a different story than 500 from
480.

## §6 Working at scale

- Load once, filter many. Keep the canonical table in memory (or the CSV on
  disk) for the whole session.
- Theme assignment and sentiment scoring on > ~2,000 verbatims: process in batches,
  persist per-record results to a side table keyed by `(source, record_id)`, and
  resume from it. Never re-score records already scored.
- For very large corpora, assign themes/sentiment on a stratified sample first to
  build the taxonomy and calibrate, then apply to the full set.
- Report the effective n at every level; if you sampled, say so and give the
  sampling scheme.
