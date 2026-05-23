#!/usr/bin/env python3
"""
FRCS Neurosurgery Flashcard Generator Pipeline
Processes Oxford Textbook of Neurological Surgery chapter by chapter.
"""

import json
import os
import re
import sys
import textwrap
import time
import anthropic
from pypdf import PdfReader

# ── Config ────────────────────────────────────────────────────────────────────
PDF_PATH = "/Users/ish/Documents/AI Playground/flashcard-generator /Document/Oxford textbook of neurological surgery.pdf"
OUTPUT_DIR = "/Users/ish/Documents/AI Playground/flashcard-generator /flashcards"
SUBJECT = "FRCS Neurosurgery Examination"
CHUNK_WORDS = 3000
CHUNK_OVERLAP = 50
RESUME_FROM = int(sys.argv[1]) if len(sys.argv) > 1 else 1

# ── Anthropic client ──────────────────────────────────────────────────────────
client = anthropic.Anthropic()

# ── Helpers ───────────────────────────────────────────────────────────────────
def extract_chapters(reader):
    chapter_pattern = re.compile(r'(?:chapter|cHAPtER|CHAPTER)\s+(\d+)\s+(.*)', re.IGNORECASE)
    chapters = {}
    for i, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
            lines = [l.strip() for l in text.split('\n') if l.strip()][:5]
            for line in lines:
                m = chapter_pattern.search(line)
                if m:
                    num = int(m.group(1))
                    title = re.sub(r'\s+\d+\s*$', '', m.group(2).strip()).strip()
                    if num not in chapters:
                        chapters[num] = (i, title)
                    break
        except Exception:
            pass
    return sorted(chapters.items())


def get_chapter_pages(chapter_list, total_pages):
    result = []
    for idx, (num, (start_page, title)) in enumerate(chapter_list):
        if idx + 1 < len(chapter_list):
            end_page = chapter_list[idx + 1][1][0] - 1
        else:
            end_page = total_pages - 1
        result.append((num, title, start_page, end_page))
    return result


def extract_chapter_text(reader, start_page, end_page):
    texts = []
    for i in range(start_page, min(end_page + 1, len(reader.pages))):
        try:
            t = reader.pages[i].extract_text() or ""
            texts.append(t)
        except Exception:
            pass
    return "\n".join(texts)


def chunk_text(text, chunk_words=3000, overlap=50):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = words[i:i + chunk_words]
        chunks.append(" ".join(chunk))
        i += chunk_words - overlap
    return chunks


def generate_flashcards_for_chunk(chunk_text, chapter_title, subject):
    prompt = f"""You are a Senior Chief Examiner with 25 years of experience setting professional {subject} exams. You have memorised the last 10 years of exam papers for this subject.

Your task: Generate the MAXIMUM possible number of high-quality flashcards from the following textbook excerpt on "{chapter_title}".

Cover EVERY: definition, mechanism, classification, formula, drug/dosage, comparison, eponym, clinical pearl, process, and examiner-favourite topic you can find.

For each card output a JSON object on one line with these exact fields:
- "q": the question (concise, exam-style)
- "a": the answer (complete, accurate)
- "category": one of: Definition | Mechanism | Classification | Drug/Dosage | Formula | Clinical | Comparison | Eponym | High-Yield
- "difficulty": one of: Foundation | Core | Advanced | Examiner-Favourite
- "examtip": one-line note on why commonly tested, or empty string

Output ONLY a JSON array of card objects. No preamble, no explanation, no markdown fences.

TEXTBOOK EXCERPT:
{chunk_text}"""

    for attempt in range(3):
        try:
            message = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=8000,
                messages=[{"role": "user", "content": prompt}]
            )
            raw = message.content[0].text.strip()
            # Strip markdown fences if present
            raw = re.sub(r'^```(?:json)?\s*', '', raw)
            raw = re.sub(r'\s*```$', '', raw)
            cards = json.loads(raw)
            return cards
        except json.JSONDecodeError as e:
            print(f"    JSON parse error on attempt {attempt+1}: {e}")
            time.sleep(2)
        except Exception as e:
            print(f"    API error on attempt {attempt+1}: {e}")
            time.sleep(5)
    return []


# ── HTML generation ───────────────────────────────────────────────────────────
def build_chapter_html(chapter_num, chapter_title, start_page, end_page, cards):
    exam_fav_count = sum(1 for c in cards if c.get('difficulty') == 'Examiner-Favourite')
    cards_json = json.dumps(cards, ensure_ascii=False)

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Chapter {chapter_num}: {chapter_title}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0f172a;color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;min-height:100vh}}
.header{{background:#1e293b;padding:20px 24px;border-bottom:1px solid #334155}}
.header h1{{font-size:1.4rem;color:#f1f5f9;margin-bottom:4px}}
.header .meta{{font-size:.85rem;color:#94a3b8}}
.badge{{display:inline-block;background:#ef4444;color:#fff;border-radius:6px;padding:2px 8px;font-size:.75rem;font-weight:700;margin-left:8px}}
.controls{{padding:16px 24px;background:#1e293b;border-bottom:1px solid #334155;display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.btn{{padding:6px 14px;border-radius:8px;border:none;cursor:pointer;font-size:.8rem;font-weight:600;transition:all .15s}}
.btn-filter{{background:#334155;color:#cbd5e1}}
.btn-filter.active{{color:#fff}}
.btn-action{{background:#6366f1;color:#fff}}
.btn-action:hover{{background:#4f46e5}}
.btn-shuffle{{background:#334155;color:#f1f5f9}}
.btn-mode{{background:#0ea5e9;color:#fff}}
.progress-bar{{height:4px;background:#334155;margin:0 24px}}
.progress-fill{{height:100%;background:#6366f1;transition:width .3s}}
.counter{{text-align:center;padding:8px;font-size:.85rem;color:#94a3b8}}
/* Study mode */
#study-mode{{padding:24px;display:flex;flex-direction:column;align-items:center}}
.card-scene{{width:100%;max-width:680px;height:320px;perspective:1000px;cursor:pointer}}
.card-inner{{width:100%;height:100%;position:relative;transform-style:preserve-3d;transition:transform .5s}}
.card-inner.flipped{{transform:rotateY(180deg)}}
.card-face{{position:absolute;width:100%;height:100%;backface-visibility:hidden;border-radius:14px;padding:28px;display:flex;flex-direction:column;justify-content:center}}
.card-front{{background:#1e293b;border:1px solid #334155}}
.card-back{{background:#1e2940;border:1px solid #4f46e5;transform:rotateY(180deg)}}
.card-question{{font-size:1.15rem;line-height:1.5;text-align:center;color:#f1f5f9}}
.card-answer{{font-size:1rem;line-height:1.6;color:#e2e8f0}}
.card-examtip{{font-style:italic;color:#fbbf24;font-size:.85rem;margin-top:12px}}
.card-tags{{display:flex;gap:6px;margin-bottom:12px;flex-wrap:wrap}}
.tag{{padding:3px 9px;border-radius:6px;font-size:.72rem;font-weight:700;color:#fff}}
.nav-row{{display:flex;gap:12px;margin-top:20px;align-items:center}}
.rating-row{{display:flex;gap:8px;margin-top:12px}}
.btn-again{{background:#ef4444;color:#fff}}
.btn-hard{{background:#f59e0b;color:#fff}}
.btn-good{{background:#10b981;color:#fff}}
.btn-easy{{background:#6366f1;color:#fff}}
/* Grid mode */
#grid-mode{{display:none;padding:20px 24px;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}}
.grid-card{{background:#1e293b;border-radius:14px;padding:18px;border:1px solid #334155;cursor:pointer}}
.grid-card .gq{{font-size:.9rem;color:#f1f5f9;margin-bottom:8px}}
.grid-card .ga{{font-size:.85rem;color:#94a3b8;display:none;margin-top:8px;border-top:1px solid #334155;padding-top:8px}}
.grid-card.revealed .ga{{display:block;color:#e2e8f0}}
.grid-card .card-tags{{margin-bottom:6px}}
/* Score panel */
#score-panel{{display:none;padding:40px 24px;text-align:center}}
#score-panel h2{{font-size:1.5rem;margin-bottom:24px;color:#f1f5f9}}
.score-grid{{display:flex;gap:16px;justify-content:center;flex-wrap:wrap}}
.score-box{{background:#1e293b;border-radius:14px;padding:20px 32px;min-width:120px}}
.score-box .count{{font-size:2rem;font-weight:700}}
.score-box .label{{font-size:.85rem;color:#94a3b8;margin-top:4px}}
/* Category colours */
.cat-Definition{{background:#6366f1}}.cat-Mechanism{{background:#0ea5e9}}.cat-Classification{{background:#f59e0b}}
.cat-Drug\/Dosage{{background:#10b981}}.cat-Formula{{background:#ec4899}}.cat-Clinical{{background:#14b8a6}}
.cat-Comparison{{background:#8b5cf6}}.cat-Eponym{{background:#f97316}}.cat-High-Yield{{background:#ef4444}}
/* Difficulty colours */
.diff-Foundation{{background:#64748b}}.diff-Core{{background:#0ea5e9}}.diff-Advanced{{background:#8b5cf6}}.diff-Examiner-Favourite{{background:#ef4444}}
</style>
</head>
<body>
<div class="header">
  <h1>Chapter {chapter_num}: {chapter_title}<span class="badge">⭐ {exam_fav_count} Exam Favourites</span></h1>
  <div class="meta">Pages {start_page+1}–{end_page+1} &nbsp;|&nbsp; <span id="total-count">{len(cards)}</span> cards &nbsp;|&nbsp; {SUBJECT}</div>
</div>
<div class="controls">
  <button class="btn btn-filter active" data-filter="all" onclick="setFilter('all',this)">All</button>
  <button class="btn btn-filter" data-filter="Examiner-Favourite" onclick="setFilter('Examiner-Favourite',this)" style="background:#ef4444;color:#fff">⭐ Exam Focus</button>
  <button class="btn btn-filter" data-filter="Definition" onclick="setFilter('Definition',this)" style="background:#6366f1;color:#fff">Definition</button>
  <button class="btn btn-filter" data-filter="Mechanism" onclick="setFilter('Mechanism',this)" style="background:#0ea5e9;color:#fff">Mechanism</button>
  <button class="btn btn-filter" data-filter="Classification" onclick="setFilter('Classification',this)" style="background:#f59e0b;color:#fff">Classification</button>
  <button class="btn btn-filter" data-filter="Drug/Dosage" onclick="setFilter('Drug/Dosage',this)" style="background:#10b981;color:#fff">Drug/Dosage</button>
  <button class="btn btn-filter" data-filter="Formula" onclick="setFilter('Formula',this)" style="background:#ec4899;color:#fff">Formula</button>
  <button class="btn btn-filter" data-filter="Clinical" onclick="setFilter('Clinical',this)" style="background:#14b8a6;color:#fff">Clinical</button>
  <button class="btn btn-filter" data-filter="Comparison" onclick="setFilter('Comparison',this)" style="background:#8b5cf6;color:#fff">Comparison</button>
  <button class="btn btn-filter" data-filter="Eponym" onclick="setFilter('Eponym',this)" style="background:#f97316;color:#fff">Eponym</button>
  <button class="btn btn-filter" data-filter="High-Yield" onclick="setFilter('High-Yield',this)" style="background:#ef4444;color:#fff">High-Yield</button>
  <button class="btn btn-shuffle" onclick="shuffle()">🔀 Shuffle</button>
  <button class="btn btn-mode" id="mode-btn" onclick="toggleMode()">☰ Grid Mode</button>
</div>
<div class="progress-bar"><div class="progress-fill" id="progress" style="width:0%"></div></div>
<div class="counter" id="counter">Card 1 of {len(cards)}</div>

<!-- Study mode -->
<div id="study-mode">
  <div class="card-scene" id="card-scene" onclick="flip()">
    <div class="card-inner" id="card-inner">
      <div class="card-face card-front">
        <div class="card-tags" id="front-tags"></div>
        <div class="card-question" id="card-q"></div>
      </div>
      <div class="card-face card-back">
        <div class="card-answer" id="card-a"></div>
        <div class="card-examtip" id="card-tip"></div>
      </div>
    </div>
  </div>
  <div class="nav-row">
    <button class="btn btn-action" onclick="prev()">← Prev</button>
    <button class="btn btn-action" onclick="flip()">Flip (Space)</button>
    <button class="btn btn-action" onclick="next()">Next →</button>
  </div>
  <div class="rating-row" id="rating-row" style="display:none">
    <button class="btn btn-again" onclick="rate('again')">1 Again</button>
    <button class="btn btn-hard" onclick="rate('hard')">2 Hard</button>
    <button class="btn btn-good" onclick="rate('good')">3 Good</button>
    <button class="btn btn-easy" onclick="rate('easy')">4 Easy</button>
  </div>
</div>

<!-- Grid mode -->
<div id="grid-mode"></div>

<!-- Score panel -->
<div id="score-panel">
  <h2>Session Complete 🎉</h2>
  <div class="score-grid">
    <div class="score-box"><div class="count" id="s-again" style="color:#ef4444">0</div><div class="label">Again</div></div>
    <div class="score-box"><div class="count" id="s-hard" style="color:#f59e0b">0</div><div class="label">Hard</div></div>
    <div class="score-box"><div class="count" id="s-good" style="color:#10b981">0</div><div class="label">Good</div></div>
    <div class="score-box"><div class="count" id="s-easy" style="color:#6366f1">0</div><div class="label">Easy</div></div>
  </div>
  <button class="btn btn-action" style="margin-top:24px" onclick="restart()">Restart</button>
</div>

<script>
const ALL_CARDS = {cards_json};
let deck = [...ALL_CARDS];
let current = 0;
let isFlipped = false;
let isGrid = false;
let currentFilter = 'all';
let ratings = {{again:0,hard:0,good:0,easy:0}};
let rated = {{}};

function catClass(c){{return 'cat-'+c.replace('/','\\/')}}
function diffClass(d){{return 'diff-'+d.replace(' ','-')}}

function tagHTML(card){{
  return `<span class="tag ${{catClass(card.category)}}">${{card.category}}</span>`+
         `<span class="tag ${{diffClass(card.difficulty)}}">${{card.difficulty}}</span>`;
}}

function render(){{
  if(deck.length===0){{document.getElementById('counter').textContent='No cards match';return;}}
  const c=deck[current];
  document.getElementById('front-tags').innerHTML=tagHTML(c);
  document.getElementById('card-q').textContent=c.q;
  document.getElementById('card-a').textContent=c.a;
  document.getElementById('card-tip').textContent=c.examtip?'💡 '+c.examtip:'';
  document.getElementById('card-inner').classList.remove('flipped');
  document.getElementById('rating-row').style.display='none';
  isFlipped=false;
  const pct=deck.length?((current+1)/deck.length*100):0;
  document.getElementById('progress').style.width=pct+'%';
  document.getElementById('counter').textContent=`Card ${{current+1}} of ${{deck.length}}`;
}}

function flip(){{
  isFlipped=!isFlipped;
  document.getElementById('card-inner').classList.toggle('flipped',isFlipped);
  document.getElementById('rating-row').style.display=isFlipped?'flex':'none';
}}

function next(){{if(current<deck.length-1){{current++;render();}}}}
function prev(){{if(current>0){{current--;render();}}}}

function rate(r){{
  rated[current]=r;ratings[r]=(ratings[r]||0)+1;
  if(Object.keys(rated).length>=deck.length){{showScore();return;}}
  next();
}}

function showScore(){{
  document.getElementById('study-mode').style.display='none';
  document.getElementById('score-panel').style.display='block';
  document.getElementById('s-again').textContent=ratings.again||0;
  document.getElementById('s-hard').textContent=ratings.hard||0;
  document.getElementById('s-good').textContent=ratings.good||0;
  document.getElementById('s-easy').textContent=ratings.easy||0;
}}

function restart(){{
  ratings={{again:0,hard:0,good:0,easy:0}};rated={{}};current=0;
  document.getElementById('score-panel').style.display='none';
  document.getElementById('study-mode').style.display='flex';
  render();
}}

function shuffle(){{
  for(let i=deck.length-1;i>0;i--){{const j=Math.floor(Math.random()*(i+1));[deck[i],deck[j]]=[deck[j],deck[i]];}}
  current=0;render();
  if(isGrid)renderGrid();
}}

function setFilter(f,btn){{
  currentFilter=f;current=0;
  document.querySelectorAll('.btn-filter').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  if(f==='all')deck=[...ALL_CARDS];
  else if(f==='Examiner-Favourite')deck=ALL_CARDS.filter(c=>c.difficulty==='Examiner-Favourite');
  else deck=ALL_CARDS.filter(c=>c.category===f);
  rated={{}};
  if(isGrid)renderGrid();else render();
}}

function toggleMode(){{
  isGrid=!isGrid;
  document.getElementById('study-mode').style.display=isGrid?'none':'flex';
  document.getElementById('grid-mode').style.display=isGrid?'grid':'none';
  document.getElementById('mode-btn').textContent=isGrid?'📖 Study Mode':'☰ Grid Mode';
  if(isGrid)renderGrid();
}}

function renderGrid(){{
  const gm=document.getElementById('grid-mode');
  gm.innerHTML=deck.map((c,i)=>`
    <div class="grid-card" onclick="this.classList.toggle('revealed')">
      <div class="card-tags">${{tagHTML(c)}}</div>
      <div class="gq">${{c.q}}</div>
      <div class="ga">${{c.a}}${{c.examtip?'<div class="card-examtip">💡 '+c.examtip+'</div>':''}}</div>
    </div>`).join('');
}}

document.addEventListener('keydown',e=>{{
  if(e.code==='Space'||e.code==='Enter'){{e.preventDefault();flip();}}
  else if(e.code==='ArrowRight')next();
  else if(e.code==='ArrowLeft')prev();
  else if(e.key==='1')rate('again');
  else if(e.key==='2')rate('hard');
  else if(e.key==='3')rate('good');
  else if(e.key==='4')rate('easy');
}});

render();
</script>
</body>
</html>'''


def build_index_html(chapter_summaries):
    cards_html = ""
    for ch in chapter_summaries:
        exam_count = ch['exam_fav']
        cards_html += f'''
    <a href="chapter_{ch['num']:02d}.html" class="ch-card">
      <div class="ch-num">Chapter {ch['num']}</div>
      <div class="ch-title">{ch['title']}</div>
      <div class="ch-meta">Pages {ch['start']+1}–{ch['end']+1}</div>
      <div class="ch-stats">
        <span class="stat">{ch['count']} cards</span>
        <span class="stat exam">⭐ {exam_count} exam</span>
      </div>
    </a>'''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{SUBJECT} — Flashcard Index</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0f172a;color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;min-height:100vh;padding:32px 24px}}
h1{{font-size:1.8rem;margin-bottom:6px}}
.subtitle{{color:#94a3b8;margin-bottom:32px;font-size:.95rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}}
.ch-card{{background:#1e293b;border-radius:14px;padding:20px;border:1px solid #334155;text-decoration:none;color:#f1f5f9;transition:border-color .15s,transform .15s;display:block}}
.ch-card:hover{{border-color:#6366f1;transform:translateY(-2px)}}
.ch-num{{font-size:.75rem;color:#6366f1;font-weight:700;text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px}}
.ch-title{{font-size:1rem;font-weight:600;margin-bottom:6px;line-height:1.3}}
.ch-meta{{font-size:.78rem;color:#64748b;margin-bottom:10px}}
.ch-stats{{display:flex;gap:8px}}
.stat{{font-size:.78rem;background:#334155;padding:3px 9px;border-radius:6px;color:#cbd5e1}}
.stat.exam{{background:#7f1d1d;color:#fca5a5}}
</style>
</head>
<body>
<h1>{SUBJECT}</h1>
<p class="subtitle">Oxford Textbook of Neurological Surgery — {sum(c['count'] for c in chapter_summaries)} total flashcards across {len(chapter_summaries)} chapters</p>
<div class="grid">{cards_html}</div>
</body>
</html>'''


# ── Main pipeline ─────────────────────────────────────────────────────────────
def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Loading PDF...")
    reader = PdfReader(PDF_PATH)
    total_pages = len(reader.pages)
    print(f"Total pages: {total_pages}")

    chapters = extract_chapters(reader)
    chapter_pages = get_chapter_pages(chapters, total_pages)
    print(f"Found {len(chapter_pages)} chapters\n")

    # Load existing index if resuming
    index_path = os.path.join(OUTPUT_DIR, "index.html")
    chapter_summaries = []

    # Load existing summaries from JSON files
    for ch_num, ch_title, start_page, end_page in chapter_pages:
        json_path = os.path.join(OUTPUT_DIR, f"chapter_{ch_num:02d}.json")
        if os.path.exists(json_path):
            with open(json_path) as f:
                data = json.load(f)
            exam_fav = sum(1 for c in data if c.get('difficulty') == 'Examiner-Favourite')
            chapter_summaries.append({
                'num': ch_num, 'title': ch_title,
                'start': start_page, 'end': end_page,
                'count': len(data), 'exam_fav': exam_fav
            })

    total_cards = 0

    for ch_num, ch_title, start_page, end_page in chapter_pages:
        if ch_num < RESUME_FROM:
            print(f"Skipping Chapter {ch_num} (resuming from {RESUME_FROM})")
            continue

        json_path = os.path.join(OUTPUT_DIR, f"chapter_{ch_num:02d}.json")
        html_path = os.path.join(OUTPUT_DIR, f"chapter_{ch_num:02d}.html")

        print(f"\n{'='*60}")
        print(f"Chapter {ch_num}: {ch_title}")
        print(f"Pages {start_page+1}–{end_page+1} ({end_page - start_page + 1} pages)")
        print(f"{'='*60}")

        # Extract text
        text = extract_chapter_text(reader, start_page, end_page)
        word_count = len(text.split())
        print(f"Extracted {word_count} words")

        if word_count < 50:
            print("  Too little text, skipping.")
            continue

        # Chunk and generate cards
        chunks = chunk_text(text, CHUNK_WORDS, CHUNK_OVERLAP)
        print(f"Split into {len(chunks)} chunks")

        all_cards = []
        for ci, chunk in enumerate(chunks):
            print(f"  Chunk {ci+1}/{len(chunks)}: generating flashcards...", end='', flush=True)
            cards = generate_flashcards_for_chunk(chunk, ch_title, SUBJECT)
            all_cards.extend(cards)
            print(f" → {len(cards)} cards (total: {len(all_cards)})")

        if not all_cards:
            print("  No cards generated, skipping.")
            continue

        # Save JSON
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(all_cards, f, ensure_ascii=False, indent=2)

        # Save HTML
        html = build_chapter_html(ch_num, ch_title, start_page, end_page, all_cards)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)

        exam_fav = sum(1 for c in all_cards if c.get('difficulty') == 'Examiner-Favourite')
        print(f"  ✓ Saved {len(all_cards)} cards ({exam_fav} exam favourites)")
        total_cards += len(all_cards)

        # Update chapter summaries (replace or append)
        existing = next((i for i, s in enumerate(chapter_summaries) if s['num'] == ch_num), None)
        summary = {
            'num': ch_num, 'title': ch_title,
            'start': start_page, 'end': end_page,
            'count': len(all_cards), 'exam_fav': exam_fav
        }
        if existing is not None:
            chapter_summaries[existing] = summary
        else:
            chapter_summaries.append(summary)
            chapter_summaries.sort(key=lambda x: x['num'])

        # Update index after each chapter
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(build_index_html(chapter_summaries))

    print(f"\n{'='*60}")
    print(f"PIPELINE COMPLETE")
    print(f"Total cards generated: {total_cards}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"{'='*60}")

    # Open index in browser
    import subprocess
    subprocess.run(['open', index_path])


if __name__ == '__main__':
    main()
