# Artifact articles

Each artifact has a folder with an `index.md`. The front matter names it and
lists the fields the site uses. The body is a markdown article for data
analysts.

```yaml
---
id: slow-blink
title: Slow blink
subtitle: Blink with a slow reopening   # shown on cards
prefix: SB                              # specimen IDs such as SB-001
aliases: [slow reopening]               # found by the search
eye: left                               # default plot view: left, right, both or ratio
related: blink                          # suggested lookalike
open_question: Why ...?                 # optional teaser on the Unclassified page
---
```

## Suggested structure

Start with one paragraph that describes what the artifact looks like. It is
shown above the main example and the specimen gallery, and on specimen pages.
Then use the sections that help. Leave out, rename, reorder or add sections
when the artifact needs it. The featured specimen (`featured: true`) is the
main example.

- **Signature**: typical duration, amplitude and slopes, which eyes are
  affected, and how it looks at other sampling rates.
- **Possible origins**: competing explanations, the evidence for each and
  how to tell them apart, for example with gaze, luminance or eye video.
- **Lookalikes**: artifacts it can be confused with and how to separate them.
- **Consequences**: what it does to baselines, evoked responses and
  comparisons between eyes when left in the data.
- **Approaches**: ways to detect, correct or exclude it. Link prominently to
  papers, packages and tutorials in any language.
- **Open questions**
- **Keeper’s notes**: practical, first-person advice from the keeper.
  A section with exactly this title appears as a highlighted note.

## Citations and equations

Add references to [references.bib](../references.bib) and cite them as
`[@hayes2016]`. A reference list appears at the end of the article. Write
equations in TeX between dollar signs, as in `$A \approx A_0 \cos\theta$`.
Link to other artifacts with `[blink](#animal/blink)`. Raw HTML is shown as
text.
