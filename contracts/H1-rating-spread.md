---
id: H1
title: How explicit ratings spread across each implicit state (descriptive analysis)
status: draft
proposition: P1
target: both
config: configs/H1.yaml
approved_by:
approved_on:
---

> Source: Master's workspace plan, 18 Dec 2026. Inherits data and filters from **S0**.

## Hypothesis
Preference within implicit feedback is a spread, not a yes or no. **[plan]**

**Falsified if:** (to define, e.g. every implicit state shows the same rating distribution)

## What it produces
The paper's first figure: the distribution of explicit ratings within each implicit state on Goodreads. **[plan]** No model is trained.

## Open questions
1. **Define the implicit states.** In Goodreads, a rating only exists once a book is rated, so "shelved / to-read" and "read but not rated" have no rating to plot. Which states will the figure compare? For example:
   - reviewed vs rated-only
   - time from adding to reading
   - re-reads
   - shelf names
   - how long a book sat on to-read
2. **Population:** training period only, or all data? (S0's look-back rule matters if this feeds E4.)
3. **Figure form:** stacked bars, box/violin plots, or a table? Raw counts or per-user normalised?
4. **Falsification criterion:** which statistic, and what threshold?

## Revisions
