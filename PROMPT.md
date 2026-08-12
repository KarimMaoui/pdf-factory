# Prompt to hand Claude for a new student

One message, one reply. Attach `content/maddy-09-en.json` to the conversation,
or drop it into a Project's knowledge once and for all.

Sonnet is the right model here. The structure is fixed, there is nothing to
reason about, only prose to write.

Replace what sits between brackets, then send.

---

Produce the content of a monthly study plan for a student, as strict JSON,
with exactly the same structure and the same field names as the attached
example file. Return the JSON only, with no commentary, no preamble, and no
code fence around it.

Student: [First Last]
Month: [November 2026]
Language: [en]
Daily tracks: [Vocabulary, TOEFL, Applications]
Minutes per track: [10]
Number of weeks: [4]
Days covered: [Monday 2 to Friday 27 November]

Starting diagnosis: [what the student handles well, what blocks them]
Goal for the month: [the target outcome, with numbers where possible]
Carried over from last month: [3 points for the recap column]
Vocabulary: [30 words, 3 sets of 10, theme if relevant]

Format constraints to respect:
- `lang` is either "en" or "zh", nothing else
- `intro.cards` holds exactly 3 entries, `intro.recap` exactly 3
- `cover.stats` holds 3 entries, each `label_lines` is at most 2 short lines
- each day holds 1 to 5 tracks, never more
- each vocabulary `gloss` stays under 95 characters, it has to fit on one line
- `dur` is written like the example, for instance "10 min"
- `vocab[].note` may be an empty string on pages without a note

---

## Once you have the reply

1. Save the JSON under `content/`, for example `content/tom-11-en.json`. The
   filename has no effect on the output, it only helps you find the plan later.
2. Validate, build, check:

```
python3 validate.py tom-11-en
python3 build.py tom-11-en
python3 check.py tom-11-en
```

`validate.py` names the missing field with its exact path. If it complains,
send the message back to Claude as is and it fixes it in one turn.

## Cheaper variant, for a plan close to an existing one

A full plan is around 250 lines of JSON. That is a lot of output tokens and it
risks being truncated near the end, which yields invalid JSON.

The cover, the method page and often the vocabulary barely change between
students: same programme, same tracks. What really changes is the `weeks`
array. So copy an existing file, and ask for that array alone:

> Here is a student's plan as JSON. Produce the `weeks` array only, for a new
> student: [name, level, goal, weaknesses, number of weeks]. Same structure,
> same tracks, same tone, same durations. Return the array only, no preamble.

Then paste it over the old `weeks` block and adjust the name and month by hand.
Three times fewer tokens and no truncation risk.
