# pdf-factory

Generates monthly study plans as print-ready PDF. The layout is frozen in
`template/`, the content lives in `content/`. One JSON file per plan and per
language. To write a plan for a new student, you never touch the template.

**Making a plan for a new student? Read [USAGE.md](USAGE.md).** It is the
step-by-step guide, written for someone who does not want to think about any of
this. The file you are reading is the reference documentation.

Output is 10 pages: cover, method page, five weekly pages, three vocabulary
reference pages. The page count follows the content, so a shorter plan produces
fewer pages.

## Getting started

macOS, one time:

```
git clone https://github.com/KarimMaoui/pdf-factory.git
cd pdf-factory
pip3 install jinja2 playwright pymupdf
python3 -m playwright install chromium
python3 check_fonts.py
```

Then confirm the whole chain works before touching real content:

```
python3 build.py test-demo-en
python3 check.py test-demo-en
```

If that prints `No overflow detected`, you are set. The PDF lands in `out/`.

## Fonts

Text width decides where lines break, and line breaks decide how tall each
block ends up. So the fonts matter more than they look.

The template was calibrated against the source PDF, which used Carlito for
body text and a wide geometric sans for headings.

**Install Carlito.** It is free, and metrically identical to Calibri, so line
breaks land exactly where the template expects them. Download it from
<https://fonts.google.com/specimen/Carlito>, open the `.ttf` files, click
Install. Without it macOS falls back to Helvetica Neue, which is narrower, so
paragraphs wrap differently and blocks shift.

Verdana ships with macOS, so headings need nothing.

Chinese uses PingFang SC, which also ships with macOS. If you want Chinese
output to match another machine exactly, install
[Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC) on both,
since no CJK font is common to macOS and Windows by default.

`python3 check_fonts.py` reports which font Chromium will actually pick for
each stack. It exits with code 1 if a stack resolves to something the template
was not calibrated for.

## Everyday use

```
python3 new.py lucas-11-en        # start from an existing plan, clear identity
python3 validate.py lucas-11-en   # check the content before building
python3 build.py lucas-11-en      # JSON to PDF
python3 check.py lucas-11-en      # sanity-check the PDF that came out

python3 build.py                  # rebuild every content/*.json
python3 check_fonts.py            # which fonts will actually be used
```

Run them in that order. A missing field would otherwise leave a silent blank
area in the PDF, whereas `validate.py` names the exact path of the offending
field, for example `weeks[2].days[4].tasks[1].dur : field missing`.

`build.py` runs that validation itself and refuses to build invalid content,
so you cannot ship a PDF with holes in it.

## New student, end to end

Three steps, about two minutes.

**1. Get the content.** Open `PROMPT.md`, copy the prompt, fill in the
brackets (student, month, tracks, number of weeks, starting diagnosis, goal),
and send it to Claude with `content/maddy-09-en.json` attached, or kept in a
Project's knowledge once and for all. One turn is enough, and Sonnet is the
right model here: the structure is fixed, there is nothing to reason about,
only prose to write.

**2. Save it.** Paste the reply into a new file under `content/`, for example
`content/tom-11-en.json`. The filename has no effect on the output, it only
helps you find the plan later.

**3. Build.**

```
python3 validate.py tom-11-en
python3 build.py tom-11-en
python3 check.py tom-11-en
```

If `validate.py` complains, send its message back to Claude as is. It fixes
it in one turn.

For the Chinese version, same thing with `lang` set to `"zh"` and a distinct
filename such as `tom-11-zh.json`.

For a plan close to an existing one, copy the file and edit only what changes.
That is faster than going through Claude at all.

Two habits worth keeping, since they cut token use sharply. Ask for the
`weeks` array alone rather than the whole file: a full plan is around 250 lines
of JSON, which is a lot of output and risks being truncated, while the cover
and method pages rarely change between students. And start a fresh
conversation per plan, because every turn resends the whole history.

## Content file structure

```
lang         "en" or "zh". Switches the font stack, CJK when zh.
student      name shown in the header of inner pages
plan_label   header subtitle, for example "September plan"
cover        watermark, name, title, subtitle[], stats[], footer, ring
intro        title, cards[3], recap_title, recap[3]
weeks[]      label, title, dates, days[] -> num, dow, tasks[] -> track, text, dur
vocab[]      title, header, note, sets[] -> label, rows[] -> word, pos, gloss
```

The number of weeks, days per week, tracks per day, vocabulary sets and rows
is free. The template adapts: the white card grows or shrinks, blocks resize,
page numbers recompute.

Two limits worth knowing. A day is designed for one to five tracks. A
vocabulary gloss is designed to fit on one line, so keep it under about 95
characters. `validate.py` warns on both.

## Files

```
template/base.html    Jinja2 template, no hardcoded text
template/style.css    the entire visual, measured to the point from the source
content/*.json        the content, one file per plan and per language

new.py                scaffolds a new content file from an existing one
validate.py           validates the schema, names missing fields
build.py              renders HTML then prints to PDF through Chromium
check.py              checks the PDF: overflow, empty pages, pagination
check_fonts.py        reports which fonts Chromium will really use
extract_from_pdf.py   one-shot, used to recover content from the source PDF

USAGE.md              step-by-step guide for making a plan, non-technical
PROMPT.md             the prompt to hand Claude, with the field-name contract
samples/              two reference PDFs, so you can see the output at a glance
out/                  build output, regenerated, not tracked
```

## Guardrails

The format has to survive months of plans written by an AI, so the checks are
code, not advice. `validate.py` runs on every build and refuses to produce a
PDF when the content does not match the template.

It repairs, in place and without asking, the damage a copy-paste out of a chat
does: a surrounding code fence, curly quotes, duplicated commas, trailing
commas, a byte order mark. None of that is worth a round trip.

It rejects, with the exact path of the offending field:

- a field name that is not in the contract, at any level, which is how AI drift
  shows up: `dur` becomes `duration`, or an extra `notes` key appears
- a missing field, or one holding the wrong type
- more than three cards, recap columns or cover stats, since those grids hold
  three at most. Fewer is fine, the grid follows the count.
- a padded task: one with an empty `text`, or a duration of `0 min`, which is
  what an AI produces when a track does not apply and it fills the slot anyway
- the same track spelled two ways, for instance `GRAMMAR` and `grammar`
- a vocabulary page whose sets do not physically fit, computed from the same
  measurements as the stylesheet. The message gives the overflow in points and
  the row count that does fit

And it flags, without blocking: mixed duration units, more tracks than the
model uses, a gloss too long for its line, a task text long enough to stretch
its row.

## Tracks

A student does not necessarily have three. `Applications` makes sense for
someone applying to university and none at all for someone else. The layout
follows the real number: one to three tracks, and the method page switches to
two columns or one on its own. Nothing has to be invented to fill a column, and
a day that skips a track simply has fewer rows.

Every message is written to be pasted straight back into the conversation. The
AI corrects it in one turn.

## Deliberate differences from the source model

Three differences are on purpose, because the source is inconsistent on these
points:

1. **Weekly banner.** In the source, weeks 2 and 3 have a 62.2pt banner
   instead of 42.8, because the label wraps onto two lines there, which pushes
   their card down by 19.6pt. Here every banner has the same height.
2. **Method page.** The source paints the third card's paragraph twice, a
   white layer over a pale green one. The generated version keeps one.
3. **Headings.** They are right-aligned on the gutter, which keeps them
   correct at any text length and in either language.

Fidelity was measured across the 20 pages of the source by comparing the
position of every line of text: 84% of lines within 3pt in English, 71% in
Chinese, with a worst case of 2pt on the cover and the vocabulary pages. The
residual gaps come from CJK line height and from one line break that falls
differently on page 3.

## Notes

- Content was recovered from the source PDF, not from a converted docx, whose
  Chinese was partly corrupted (characters mapped into the Kangxi Radicals
  block) and whose layout had collapsed into 420 floating text boxes.
- Checkboxes are CSS borders, so they cannot be clipped the way they were in
  the docx.
- Page numbers are handled by the template rather than by Chromium, to stay
  consistent with the source.
