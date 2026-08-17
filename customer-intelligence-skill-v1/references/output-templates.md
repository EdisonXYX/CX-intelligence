# Output templates

Every answer, whatever the template, follows the same order: **direct answer → evidence
→ quotes → scope → caveats.** Lead with the finding. The reader is usually a product,
CX, or complaints lead who wants the "so what" in the first three lines.

Common footer for all templates:

```
Scope: <source> · <date range> · <filters> · n = <effective n> (<excluded n> excluded: <why>)
(one scope line per source when several are reported)
Method: taxonomy <seeded from X | emergent> · sentiment <text-inferred | labelled | both, agreement NN%>
Caveats: <low-base flags, sources without dates, sampling>
```

---

## T1 — Ranked themes (P1)

```
## Top themes — <source>, <period>   ← repeat the whole block per source

<One-paragraph answer: the top 3 themes, their combined share, and the single most
notable thing about the distribution.>

| # | Theme | Volume | % of source | Top product / channel | Neg. rate* | Escalated* |
|---|-------|-------:|------------:|-----------------------|-----------:|-----------:|
| 1 | …     |        |             |                       |            |            |
| … | Other / long tail (k themes < min_support) | | | | | | |
| — | **Total** | <n> | 100% | | | | |
*only where the source has the field

### Theme detail (top N)
**<Theme>** — <one-line definition>. <Why it ranks here; segment concentration.>
> "<quote>" — <source>, <date>, id <record_id>
> "<quote>" — …

<footer>
```

## T2 — Theme trend (P2)

```
## Themes increasing / decreasing — <current window> vs <comparison window>

<Answer: what rose, what fell, what's driving the biggest mover.>

| Theme | Prior | Current | Δ | Δ % | Direction | Flag |
|-------|------:|--------:|--:|----:|:---------:|------|
| …     |       |         |   |     | ▲ ▼ →     | low-base / — |

Corpus volume: prior <n> → current <n> (Δ%) — <note if theme moves are just volume>

### Biggest movers
**<Theme> ▲ +NN%** — <segment shift explanation>
> "<recent quote>" — <source>, <date>, id
<footer>
```

## T3 — Emerging themes (P3)

```
## Emerging sentiment themes — past <N> days (<start> → <end>)

<Answer: N new themes, M newly significant; the one to act on first.>

**New**
| Theme | Window vol | Prior vol | Sentiment | Intensity | First seen | Trajectory |
**Newly significant**
| Theme | Window vol | Prior vol | Neg. share now / before | Intensity | Trajectory |

### Detail
**<Theme>** (New · <vol> · <sentiment>) — <what it is>
> "<most recent quote>" — <source>, <date>, id
<footer>
```

## T4 — Sentiment time series (P4)

```
## Client sentiment by <month|quarter> — <range>, <drill-down if any>

<Answer: direction over the range, size of the move, what explains it.>

| Period | n | Mean score | % neg | % pos | Labelled neg %* | Top negative driver | Top positive driver | Conf. |
|--------|--:|-----------:|------:|------:|----------------:|---------------------|---------------------|-------|
| …      |   |            |       |       |                 |                     |                     | low / ok |

<If a metric correlates: "Resolution time and % negative move together (r = …); months
over X days average Y pts worse.">

### What moved and why
<biggest period-over-period change, the theme(s) that explain it, quotes>
<footer — must include: scoring method held constant across series>
```

## T5 — Summary (P5)

```
## Summary — <scope>

<150–250 word narrative: what was raised (in proportion), how it was expressed,
what was asked for, what's unresolved. Each claim ends with [id, id].>

**Key points**
- <point> [ids]
- …

**In their words**
> "<client quote>" — call transcript, <date>, id            ← client speech
> "<narrative>" — complaint narrative, <date>, id           ← staff-written

**Outliers worth seeing**
- <single high-intensity record and why> [id]
<footer>
```

## T6 — Opportunity signals (P6)

```
## Opportunity signals from call transcripts — <scope>

<Answer in one line: N stated-need signals, M possible-fit, concentrated in <area>.>

| # | Client / segment | Signal | Type | Product area | Evidence (quote) | Date · id | Confidence |
|---|------------------|--------|:----:|--------------|------------------|-----------|:----------:|
|   |                  |        | stated-need / possible-fit | | "…" | | high / med / low |

Excluded from scan: <n> calls (complaint / fraud / hardship / dispute themes).

**Review required.** These signals are advisory. Each traces to a client statement
quoted above; none derives from demographic or inferred attributes. Suitability,
consent, and fair-treatment review is required before any client contact.
<footer>
```
