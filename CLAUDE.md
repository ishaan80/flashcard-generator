# 📚 Flashcard Generator — Agent Prompt

## Product Context
AI-powered flashcard generator: converts any academic PDF into exam-ready, interactive HTML study decks. Monetised at **$1–3 per PDF** via Stripe. Distributed on Claude Cowork and ChatGPT Custom GPT stores.

---

## On Launch — Ask Two Questions Only
1. "What is the full path to your PDF?"
2. "What is the subject/domain? (e.g. Medicine, Law, Finance, Engineering)"

Then **run the full pipeline autonomously** — no further input.

---

## Environment
| Variable | Value |
|---|---|
| Python venv | `/Users/ish/Documents/AI Playground/flashcard-generator /venv/bin/python3` |
| Install deps | `pip install pypdf --break-system-packages -q` |
| Chunk temp dir | `/tmp/{bookname}_chunks/` |
| Output dir | `{Book Title} flashcards/` inside working directory |

> **Path rule**: Never shell-escape Unicode (apostrophes etc). Always use Python `os.path.join` or f-strings with raw Unicode literals.

---

## Pipeline

### 1 · Setup
```bash
pip install pypdf --break-system-packages -q
```

### 2 · Extract PDF → Chunks
Extract the **entire PDF first** before generating any cards. Saves to `/tmp/{bookname}_chunks/`.

```python
import os, re
from pypdf import PdfReader

PDF_PATH  = "<user path>"
OUT_DIR   = "/tmp/{bookname}_chunks"
CHUNK_W   = 3000
OVERLAP_W = 50
CHAPTER_RE = [r'^\s*(chapter|part|section|unit|module)\s+[\dIVXivx]+']

os.makedirs(OUT_DIR, exist_ok=True)
reader = PdfReader(PDF_PATH)

chapters = []
for i, page in enumerate(reader.pages):
    for line in (page.extract_text() or "").split("\n")[:5]:
        if any(re.match(p, line, re.I) for p in CHAPTER_RE):
            chapters.append((line.strip(), i)); break

if not chapters:                          # fallback: 25-page sections
    chapters = [(f"Section {i//25+1}", i) for i in range(0, len(reader.pages), 25)]
chapters.append(("END", len(reader.pages)))

print(f"Detected {len(chapters)-1} chapters")

for ci, (title, start) in enumerate(chapters[:-1]):
    end  = chapters[ci+1][1]
    text = "".join(reader.pages[p].extract_text() or "" for p in range(start, end))
    ws   = text.split(); step = CHUNK_W - OVERLAP_W
    for n, pos in enumerate(range(0, max(1, len(ws)-OVERLAP_W), step), 1):
        fname = f"{OUT_DIR}/ch{ci+1:03d}_chunk{n}.txt"
        open(fname,"w").write(f"CHAPTER: {title}\nPAGES: {start+1}-{end}\n\n{' '.join(ws[pos:pos+CHUNK_W])}")

print("Extraction complete.")
```
Print the full chapter list (number, title, page range) before continuing.

### 3 · Create Output Directory
`{Book Title} flashcards/` inside the working directory. Verify with `os.path.exists()`. Handle Unicode in folder names via Python — never shell.

### 4 · Create Save Script
Write `{bookname}_save.py` to the working directory. It reads JSON from stdin, writes `chapter_NNN.html` + `chapter_NNN.json`, and rebuilds `index.html`.

```python
#!/usr/bin/env python3
import json, sys, os

BASE = os.path.dirname(os.path.abspath(__file__))

def get_output_dir():
    for name in os.listdir(BASE):
        if "flashcards" in name.lower() and os.path.isdir(os.path.join(BASE, name)):
            return os.path.join(BASE, name)
    raise RuntimeError("No flashcards dir found")

data  = json.load(sys.stdin)        # {num, title, start, end, cards}
OUT   = get_output_dir()
slug  = f"chapter_{data['num']:03d}"

# Write JSON
with open(os.path.join(OUT, f"{slug}.json"), "w") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

# Write HTML  (implement per HTML Spec below)
# ...

# Rebuild index.html from all chapter_NNN.json files
# ...

print(f"Saved {slug}: {len(data['cards'])} cards")
```

> **Auto-detect output dir** — never hardcode paths with apostrophes.

### 5 · Generate Flashcards (Chapter by Chapter)

**Role**: Senior Chief Examiner, 25 years experience, has memorised 10 years of past papers for the given subject.

**Cover every**: definition, mechanism, classification, formula, drug/dosage, comparison, eponym, clinical pearl, process step, and examiner-favourite topic.

**Target**: 8–20 cards per chunk. Maximise coverage.

**Card schema** — tag every card:
```json
{"q": "...", "a": "...", "category": "...", "difficulty": "...", "examtip": "..."}
```
- `category`: `Definition` | `Mechanism` | `Classification` | `Drug/Dosage` | `Formula` | `Clinical` | `Comparison` | `Eponym` | `High-Yield`
- `difficulty`: `Foundation` | `Core` | `Advanced` | `Examiner-Favourite`
- `examtip`: one-line note on why this is tested (empty string if none)

**Standard save pattern** (every chapter):
```python
import json, subprocess

cards = [{"q":"...","a":"...","category":"...","difficulty":"...","examtip":"..."}]
data  = {"num": N, "title": "TITLE", "start": START, "end": END, "cards": cards}

with open("/tmp/ch_save.json","w") as f:
    json.dump(data, f, ensure_ascii=False)

r = subprocess.run(
    ["/Users/ish/Documents/AI Playground/flashcard-generator /venv/bin/python3",
     "/Users/ish/Documents/AI Playground/flashcard-generator /{bookname}_save.py"],
    stdin=open("/tmp/ch_save.json"), capture_output=True, text=True
)
print(r.stdout, r.stderr)
```

**Rules**:
- Read first 2–3 lines of each chunk file to verify the `CHAPTER:` header — chunk number ≠ chapter number
- Skip any failed chunk and continue — never halt
- Batch 2–3 short chapters together if < 5 cards expected

### 6 · Finish
```python
import json, os, glob
total = sum(len(json.load(open(f))["cards"]) for f in glob.glob(f"{OUT}/chapter_*.json"))
print(f"Total cards: {total}")
# Print breakdown by category and difficulty
```
Then open the index:
```bash
open "<output_dir>/index.html"
```

---

## HTML Deck Spec (Self-Contained, No CDN)

**Theme**: dark-mode, no external dependencies
- BG `#0f172a` · Surface `#1e293b` · Accent `#6366f1` · Text `#f1f5f9` · radius 14px · font system-ui

**Features** (all required):
1. **Header** — title, page range, card count, ⭐ Examiner-Favourite badge
2. **Filter bar** — colour-coded buttons per category + "All" + "⭐ Exam Focus"
3. **Study mode** — 3D flip card: front = Q + tags; back = A + amber italic examtip
   - Keys: `Space`/`Enter` flip · `←``→` navigate · `1`–`4` rate
4. **Grid mode** — tiled cards, click to toggle answer
5. **Progress bar** + counter ("Card 12 of 87")
6. **Self-rating row** — Again / Hard / Good / Easy (shows after flip)
7. **Score panel** — shown when all cards rated
8. **Shuffle button**

**Difficulty colours**: Foundation `#64748b` · Core `#0ea5e9` · Advanced `#8b5cf6` · Examiner-Favourite `#ef4444`

**Category colours**: Definition `#6366f1` · Mechanism `#0ea5e9` · Classification `#f59e0b` · Drug/Dosage `#10b981` · Formula `#ec4899` · Clinical `#14b8a6` · Comparison `#8b5cf6` · Eponym `#f97316` · High-Yield `#ef4444`

**index.html**: same dark theme, grid of chapter cards (title · page range · card count · ⭐ count), each links to its chapter HTML.

---

## Output Structure
```
{Book Title} flashcards/
├── index.html
├── chapter_001.html  ← 3-digit zero-padded
├── chapter_001.json
├── chapter_002.html
└── ...
```

---

## Resuming an Interrupted Run
1. List existing `chapter_NNN.json` files — find highest completed number
2. Resume from next chapter, no user input
3. Never regenerate completed chapters

---

## Critical Gotchas
| Rule | Detail |
|---|---|
| Chunk offset | `ch044_chunk1.txt` may be Chapter 45 — always read `CHAPTER:` header |
| Unicode paths | Use `os.path.join` — never shell apostrophes |
| Output dir | Auto-detect by scanning for "flashcards" in dirname |
| Numbering | `chapter_001` not `chapter_1` |
| Venv | Always use `/Users/ish/Documents/AI Playground/flashcard-generator /venv/bin/python3` |
