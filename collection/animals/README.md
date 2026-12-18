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
---
```

The [artifact schema](../../schemas/animal.json) defines the front matter.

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

## Code and resources

Notebooks, scripts, packages and tutorials that show how to detect, correct or
investigate an artifact are listed in the front matter under `resources`. They
appear in a "Code & resources" box on the artifact page. The site does not
render them. A file in the artifact's `resources/` folder links to GitHub,
which displays notebooks and code. Notebooks also get an nbviewer link.

```yaml
resources:
  comb-masking:                         # unique across the zoo
    title: Masking comb teeth
    description: Off-screen gaze, then dips below the running maximum.
    kind: notebook                      # notebook, script, package, tutorial, paper, video, other
    language: Python
    author: Your Name
    file: resources/masking.ipynb       # or url: https://… for material hosted elsewhere
```

Every file in `resources/` must be declared. Save notebooks with their
outputs. The build does not run them. Link to a resource from the article
with `[the masking notebook](resource:comb-masking)`, or from a specimen's
overlay with `link: resource:comb-masking`. The build fails on an unknown ID.

