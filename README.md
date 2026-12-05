# pre-calculus-tutor

A study guide that maps Duolingo Math units to the sections of a specific
precalculus textbook, so a student following the book knows which Duolingo
units to practice before or alongside each section, and which sections the
app does not cover at all.

Textbook followed: Larson, *Precalculus with Limits*, 2nd edition.

## License

Code is licensed under the [Apache License 2.0](LICENSE). Content (the data
files, mappings, planning documents, and generated tutorial) is licensed under
[CC BY 4.0](LICENSE-CC-BY-4.0). Textbook titles and Duolingo unit names are
third-party material cited under fair use and are not covered by either
license; see [NOTICE](NOTICE).

## Content policy (fair use)

This repository stores only the textbook's chapter and section titles, page
numbers, and bibliographic data, for the purpose of reference and citation.
It does not and must not contain textbook prose, exercises, answers, figures,
or scanned pages, nor Duolingo screenshots or lesson content. Duolingo unit
names are recorded as observed in the app or in a published course listing,
and outputs cite each unit the way the app shows it: grade, group, and the
unit's place in the group (for example Grade 12, Trig functions, unit 4 of 6).

## The mapping index

[`docs/mapping-index.md`](docs/mapping-index.md) is the reference view: for
every chapter and section of the book, the Duolingo units to practise, with
a coverage rating and a note, laid out as one lane per Duolingo grade or
topic in the order the app presents them. Chapters 1 through 3 are mapped
and reviewed, chapter 4 is mapped as a draft, and later chapters are
placeholders.

## Track your progress

Download either file from `dist/` (no build needed):

- [`progress-tracker.xlsx`](dist/progress-tracker.xlsx): a workbook with a
  **By section** sheet (book order) and a **By lane** sheet (the same units
  grouped by chapter and Duolingo grade or topic, in the order the app shows
  them). Set each row's Status to *Not started*, *In progress*, or *Done*;
  the **Chapters** sheet totals up as you go. Opens in Excel, Google Sheets,
  and LibreOffice.
- [`progress-checklist.pdf`](dist/progress-checklist.pdf): the same checklist
  on paper, each chapter starting on a new page, with a checkbox per textbook section and
  per Duolingo unit in app order.
- [`checklists/chapter-N.pdf`](dist/checklists/): one printable handout per
  chapter, built with LaTeX. Each has four parts: read the sections, practise
  the Duolingo units lane by lane, work the book-only topics section by
  section, and finish with the chapter summary, review, and test pages.

All of these cover chapters 1 through 4. Chapter 4 is a draft until its
mapping has been reviewed, and its checklist says so.

## Building

```bash
pip install -r requirements.txt
python scripts/build_index.py          # validates data/ and writes docs/mapping-index.md
python scripts/build_index.py --check  # validate only
python scripts/build_tracker.py        # writes dist/progress-tracker.xlsx and dist/progress-checklist.pdf
python scripts/build_checklists.py     # writes dist/checklists/chapter-N.tex and .pdf (needs TeX Live)
python -m unittest                     # run the tests
```

The build validates all three data files first (every section has one
mapping entry, every unit id resolves, each grade's and topic's units match
its recorded total (a pending grade may be short of it, never over), no images
under `data/`) and refuses to overwrite the index if anything fails.

## Layout

- `data/textbook/` — textbook structure (chapters, sections, pages, citation)
- `data/duolingo/` — Duolingo Math inventory: every grade (with its groups) and topic with its units in path order
- `data/mappings/` — reviewed section-to-unit mappings with coverage ratings
- `docs/` — the generated mapping index
- `dist/` — the generated tracker workbook and printable checklist
- `precalc_tutor/` — loader, validator, lane derivation, and index renderer
- `scripts/` — build entry points
- `tests/` — unit tests (`python -m unittest`)
- `openspec/` — planning artifacts; this project uses
  [OpenSpec](https://github.com/Fission-AI/OpenSpec) for spec-driven changes

## Planned deliverables

1. **Mapping data and index** (`map-duolingo-to-textbook`): validated
   catalogs of textbook sections and Duolingo grades, topics, and units, a
   reviewed mapping with coverage ratings, and a Markdown index with lanes
   showing which units to follow for each chapter and section.
2. **Progress tracker** (`progress-tracker-spreadsheet`): a workbook students
   fill in at the Duolingo unit level, in book order and in Duolingo order,
   with live per-chapter completion, plus a printable checklist PDF.
3. **Chapter study guides** (`chapter-study-guides`): one LaTeX-built PDF per
   chapter with a plain-language tutorial, original worked examples and
   practice problems with answers, TI-84 Plus CE procedures, common errors,
   and tricks, plus a combined book.

## Workflow

Changes are planned and tracked with OpenSpec, in the order listed above:

```bash
npx @fission-ai/openspec list
npx @fission-ai/openspec status --change map-duolingo-to-textbook
```

In Claude Code, `/opsx:apply` implements the tasks of a change and
`/opsx:archive` finalizes it.
