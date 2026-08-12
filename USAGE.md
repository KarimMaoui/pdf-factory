# How to make a plan for a new student

This is the day-to-day guide. Setup was done once, you do not need to repeat
it. If a command fails, jump to **When something goes wrong** at the bottom.

You will do five things: open the terminal, ask the AI for the content, save
it, run one command, open the PDF.

---

## Step 1. Open the terminal in the right folder

Press `Cmd` + `Space`, type `Terminal`, press Enter. A window with text appears.

Type this and press Enter:

```
cd ~/pdf-factory
```

That moves you into the project folder. Every command below has to be typed in
this window.

If you get `no such file or directory`, the folder is somewhere else. Type
`cd ` (with the space), then drag the `pdf-factory` folder from Finder into the
terminal window, then press Enter.

---

## Step 2. Ask the AI for the content

Open `PROMPT.md` in the project folder. Copy the prompt it contains, fill in
the brackets with the new student's details, and send it to Claude.

Attach `content/maddy-09-en.json` to the conversation, so the AI has a working
example of the exact format. If you use a Project, put that file in the
Project's knowledge once and you never attach it again.

**Use Sonnet, not Opus.** The structure is fixed, there is nothing to think
about, only text to write. Opus costs several times more for the same result.

Three habits that keep this cheap and reliable:

- One new conversation per plan. Every message in a conversation resends the
  whole history, so a long conversation gets expensive fast.
- Ask for the `weeks` block alone when the new plan follows the same programme.
  A full file is around 250 lines, which can get cut off at the end. The cover
  and method pages rarely change between students.
- Never accept a reply that starts with an explanation. You want the JSON and
  nothing else. If the AI adds commentary, tell it "JSON only, no commentary"
  and it complies.

---

## Step 3. Save the content

Create a new file in the `content/` folder. Name it after the student and the
month, for example `tom-11-en.json`. The name has no effect on the PDF, it just
helps you find it later. Keep the `-en` or `-zh` ending, it is a useful habit.

Paste the AI's reply into it and save.

**Do not use TextEdit.** It replaces straight quotes `"` with curly quotes `“`
and can save the file as `.rtf`, both of which break the file. Use VS Code, or
any code editor. If you only have TextEdit, the tools below will repair the
quotes automatically, but the `.rtf` problem they cannot fix.

---

## Step 4. Build the PDF

One command. Replace `tom-11-en` with your filename, without `.json`:

```
python3 build.py tom-11-en
```

If it worked you see:

```
  tom-11-en.json -> out/tom-11-en.pdf
```

Then check the result:

```
python3 check.py tom-11-en
```

You want to read `No overflow detected.` at the end.

---

## Step 5. Open the PDF

```
open out/tom-11-en.pdf
```

Read it once before sending it to the student. The tools check the shape of the
document, not whether the content makes sense.

---

## For the Chinese version

Same plan, same student, second file. Copy the JSON, name it `tom-11-zh.json`,
change `"lang": "en"` to `"lang": "zh"` on the first line, and have the AI
translate the text fields. Then build it the same way.

Keep the two files separate. One file makes one PDF.

---

## When something goes wrong

The tools are built to tell you what is wrong rather than fail silently. Read
the message, it names the exact field.

**`ERROR ... : field missing`**
The AI dropped a field. Copy the whole error message, paste it back into the
conversation, and say "fix this and return the corrected JSON only". It fixes
it in one turn.

**`ERROR ... : unexpected field`**
The AI renamed or invented a field. Same fix: paste the message back. The
message lists which field names are allowed at that spot.

**`ERROR ... : 2 cards, 3 are required`**
The method page has three columns, so it needs exactly three. Same fix.

**`ERROR ... the same track is spelled several ways`**
The AI wrote `GRAMMAR` in one place and `grammar` in another. Same fix.

**`ERROR invalid JSON at line 42`**
A punctuation problem, usually a missing or extra comma. The message shows you
the line. Either fix that line yourself, or paste the message back to the AI.

**`fixed removed the surrounding code fence`**
Not an error. The AI wrapped its reply in a code block and the tool cleaned it
up for you. Nothing to do.

**`note ...`**
A remark, not a blocker. The PDF was still built. Worth reading, because a
note like `gloss : 112 characters, designed to fit on one line` means something
will look slightly cramped.

**`command not found: python3`**
The terminal is not in the project folder, or the setup was undone. Go back to
step 1.

**Nothing happens for ten seconds after `build.py`**
Normal. It starts a headless browser to print the PDF.

---

## The one rule

Never edit anything inside the `template/` folder. That is where the visual
lives, and it is calibrated to the model. Everything you change lives in
`content/`.

If a plan needs a layout that the template cannot express, that is a template
change, not a content change. Ask before touching it.
