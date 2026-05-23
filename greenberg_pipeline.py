#!/usr/bin/env python3
"""
Greenberg's Handbook of Neurosurgery - Flashcard Generator Pipeline
Processes all 115 chapters using PDF bookmarks for accurate chapter boundaries.
"""

import json
import os
import re
import sys
import time
import anthropic
from pypdf import PdfReader

# ── Config ────────────────────────────────────────────────────────────────────
PDF_PATH = "/Users/ish/Documents/AI Playground/flashcard-generator /Document/Greenberg\u2019s Handbook of Neurosurgery, 10e, 2023.pdf"
OUTPUT_DIR = "/Users/ish/Documents/AI Playground/flashcard-generator /Greenberg\u2019s Handbook of Neurosurgery flashcards"
SUBJECT = "Neurosurgery (Greenberg's Handbook)"
CHUNK_WORDS = 3000
CHUNK_OVERLAP = 50
RESUME_FROM = int(sys.argv[1]) if len(sys.argv) > 1 else 1

# ── Anthropic client ──────────────────────────────────────────────────────────
client = anthropic.Anthropic()

# ── Chapter extraction via bookmarks ─────────────────────────────────────────
def get_chapters(reader):
    outline = reader.outline
    def flatten(items, depth=0):
        results = []
        for item in items:
            if isinstance(item, list):
                results.extend(flatten(item, depth+1))
            else:
                try:
                    page = reader.get_destination_page_number(item)
                    results.append((depth, page+1, item.title))
                except:
                    pass
        return results

    entries = flatten(outline)
    # Only top-level entries, skip front matter (p1) and index (p1932+)
    raw = [(pg, title) for depth, pg, title in entries if depth == 0 and pg > 56 and pg < 1932]

    chapters = []
    for i, (start_pg, pdf_title) in enumerate(raw):
        end_pg = raw[i+1][0] - 1 if i+1 < len(raw) else 1931

        # Extract chapter title from first page text
        try:
            text = reader.pages[start_pg-1].extract_text() or ''
            lines = [l.strip() for l in text.split('\n') if l.strip() and '14.02.23' not in l]
            title = lines[0] if lines else pdf_title
            # Strip leading "Part X" prefix
            title = re.sub(r'^Part\s+[IVXLC]+\s*', '', title).strip()
            # Strip leading chapter number
            title = re.sub(r'^\d+\s+', '', title).strip()
            if not title or len(title) < 4:
                title = lines[1] if len(lines) > 1 else pdf_title
                title = re.sub(r'^\d+\s+', '', title).strip()
        except:
            title = pdf_title

        # Skip pure "Part X" header pages (very short chapters that are just dividers)
        chapters.append({
            'num': i + 1,
            'title': title,
            'start': start_pg - 1,  # 0-indexed
            'end': end_pg - 1,      # 0-indexed
        })

    return chapters


# ── Text extraction ───────────────────────────────────────────────────────────
def extract_text(reader, start_page, end_page):
    texts = []
    for i in range(start_page, min(end_page + 1, len(reader.pages))):
        try:
            t = reader.pages[i].extract_text() or ""
            texts.append(t)
        except:
            pass
    return "\n".join(texts)


def chunk_text(text, chunk_words=3000, overlap=50):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunks.append(" ".join(words[i:i + chunk_words]))
        i += chunk_words - overlap
    return chunks


# ── Flashcard generation ──────────────────────────────────────────────────────
def generate_cards(chunk, chapter_title):
    prompt = f"""You are a Senior Chief Examiner with 25 years of experience setting professional Neurosurgery board exams. You have memorised the last 10 years of exam papers for this subject.

Your task: Generate the MAXIMUM possible number of high-quality flashcards from the following textbook excerpt on "{chapter_title}".

Cover EVERY: definition, mechanism, classification, formula, drug/dosage, comparison, eponym, clinical pearl, process, and examiner-favourite topic you can find.

For each card output a JSON object with these exact fields:
- "q": the question (concise, exam-style)
- "a": the answer (complete, accurate)
- "category": one of: Definition | Mechanism | Classification | Drug/Dosage | Formula | Clinical | Comparison | Eponym | High-Yield
- "difficulty": one of: Foundation | Core | Advanced | Examiner-Favourite
- "examtip": one-line note on why commonly tested, or empty string

Output ONLY a JSON array of card objects. No preamble, no explanation, no markdown fences.

TEXTBOOK EXCERPT:
{chunk}"""

    for attempt in range(3):
        try:
            msg = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=8000,
                messages=[{"role": "user", "content": prompt}]
            )
            raw = msg.content[0].text.strip()
            raw = re.sub(r'^```(?:json)?\s*', '', raw)
            raw = re.sub(r'\s*```$', '', raw)
            return json.loads(raw)
        except json.JSONDecodeError as e:
            print(f"    JSON parse error attempt {attempt+1}: {e}")
            time.sleep(2)
        except Exception as e:
            print(f"    API error attempt {attempt+1}: {e}")
            time.sleep(5)
    return []


# ── HTML generation ───────────────────────────────────────────────────────────
def build_chapter_html(ch_num, ch_title, start_page, end_page, cards):
    exam_fav = sum(1 for c in cards if c.get('difficulty') == 'Examiner-Favourite')
    cards_json = json.dumps(cards, ensure_ascii=False)

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Ch {ch_num}: {ch_title}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0f172a;color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;min-height:100vh}}
.hdr{{background:#1e293b;padding:18px 24px;border-bottom:1px solid #334155}}
.hdr h1{{font-size:1.3rem;margin-bottom:4px}}
.hdr .meta{{font-size:.82rem;color:#94a3b8}}
.badge{{display:inline-block;background:#ef4444;color:#fff;border-radius:6px;padding:2px 8px;font-size:.72rem;font-weight:700;margin-left:8px}}
.ctrl{{padding:14px 24px;background:#1e293b;border-bottom:1px solid #334155;display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.btn{{padding:6px 13px;border-radius:8px;border:none;cursor:pointer;font-size:.78rem;font-weight:600;transition:opacity .15s}}
.btn:hover{{opacity:.85}}
.bf{{background:#334155;color:#cbd5e1}}.bf.active{{outline:2px solid #fff}}
.pbar{{height:4px;background:#334155}}
.pfill{{height:100%;background:#6366f1;transition:width .3s}}
.ctr{{text-align:center;padding:7px;font-size:.82rem;color:#94a3b8}}
#study{{padding:20px 24px;display:flex;flex-direction:column;align-items:center}}
.scene{{width:100%;max-width:680px;height:320px;perspective:1000px;cursor:pointer}}
.inner{{width:100%;height:100%;position:relative;transform-style:preserve-3d;transition:transform .5s}}
.inner.flipped{{transform:rotateY(180deg)}}
.face{{position:absolute;width:100%;height:100%;backface-visibility:hidden;border-radius:14px;padding:24px;display:flex;flex-direction:column;justify-content:center}}
.front{{background:#1e293b;border:1px solid #334155}}
.back{{background:#1e2940;border:1px solid #4f46e5;transform:rotateY(180deg)}}
.cq{{font-size:1.1rem;line-height:1.5;text-align:center;color:#f1f5f9}}
.ca{{font-size:.95rem;line-height:1.6;color:#e2e8f0}}
.tip{{font-style:italic;color:#fbbf24;font-size:.82rem;margin-top:10px}}
.tags{{display:flex;gap:5px;margin-bottom:10px;flex-wrap:wrap}}
.tag{{padding:3px 8px;border-radius:6px;font-size:.7rem;font-weight:700;color:#fff}}
.nav{{display:flex;gap:10px;margin-top:18px}}
.rat{{display:flex;gap:8px;margin-top:10px}}
#grid{{display:none;padding:18px 24px;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px}}
.gc{{background:#1e293b;border-radius:12px;padding:16px;border:1px solid #334155;cursor:pointer}}
.gc .gq{{font-size:.88rem;color:#f1f5f9;margin-bottom:6px}}
.gc .ga{{font-size:.83rem;color:#94a3b8;display:none;margin-top:8px;border-top:1px solid #334155;padding-top:8px}}
.gc.rev .ga{{display:block;color:#e2e8f0}}
#score{{display:none;padding:40px 24px;text-align:center}}
#score h2{{font-size:1.4rem;margin-bottom:20px}}
.sg{{display:flex;gap:14px;justify-content:center;flex-wrap:wrap}}
.sb{{background:#1e293b;border-radius:12px;padding:18px 28px;min-width:110px}}
.sb .n{{font-size:1.8rem;font-weight:700}}
.sb .l{{font-size:.82rem;color:#94a3b8;margin-top:3px}}
.cat-Definition{{background:#6366f1}}.cat-Mechanism{{background:#0ea5e9}}.cat-Classification{{background:#f59e0b}}
.cat-Drug_Dosage{{background:#10b981}}.cat-Formula{{background:#ec4899}}.cat-Clinical{{background:#14b8a6}}
.cat-Comparison{{background:#8b5cf6}}.cat-Eponym{{background:#f97316}}.cat-High-Yield{{background:#ef4444}}
.diff-Foundation{{background:#64748b}}.diff-Core{{background:#0ea5e9}}.diff-Advanced{{background:#8b5cf6}}.diff-Examiner-Favourite{{background:#ef4444}}
</style>
</head>
<body>
<div class="hdr">
  <h1>Chapter {ch_num}: {ch_title}<span class="badge">⭐ {exam_fav} Exam Favourites</span></h1>
  <div class="meta">Pages {start_page+1}–{end_page+1} &nbsp;|&nbsp; {len(cards)} cards &nbsp;|&nbsp; {SUBJECT}</div>
</div>
<div class="ctrl">
  <button class="btn bf active" onclick="filt('all',this)">All</button>
  <button class="btn" style="background:#ef4444;color:#fff" onclick="filt('__ef',this)">⭐ Exam Focus</button>
  <button class="btn" style="background:#6366f1;color:#fff" onclick="filt('Definition',this)">Definition</button>
  <button class="btn" style="background:#0ea5e9;color:#fff" onclick="filt('Mechanism',this)">Mechanism</button>
  <button class="btn" style="background:#f59e0b;color:#fff" onclick="filt('Classification',this)">Classification</button>
  <button class="btn" style="background:#10b981;color:#fff" onclick="filt('Drug/Dosage',this)">Drug/Dosage</button>
  <button class="btn" style="background:#ec4899;color:#fff" onclick="filt('Formula',this)">Formula</button>
  <button class="btn" style="background:#14b8a6;color:#fff" onclick="filt('Clinical',this)">Clinical</button>
  <button class="btn" style="background:#8b5cf6;color:#fff" onclick="filt('Comparison',this)">Comparison</button>
  <button class="btn" style="background:#f97316;color:#fff" onclick="filt('Eponym',this)">Eponym</button>
  <button class="btn" style="background:#ef4444;color:#fff" onclick="filt('High-Yield',this)">High-Yield</button>
  <button class="btn" style="background:#334155;color:#f1f5f9" onclick="shuffle()">🔀 Shuffle</button>
  <button class="btn" style="background:#0ea5e9;color:#fff" id="mbtn" onclick="toggleMode()">☰ Grid</button>
</div>
<div class="pbar"><div class="pfill" id="pf" style="width:0%"></div></div>
<div class="ctr" id="ctr">Card 1 of {len(cards)}</div>
<div id="study">
  <div class="scene" onclick="flip()">
    <div class="inner" id="inner">
      <div class="face front"><div class="tags" id="ftags"></div><div class="cq" id="cq"></div></div>
      <div class="face back"><div class="ca" id="ca"></div><div class="tip" id="tip"></div></div>
    </div>
  </div>
  <div class="nav">
    <button class="btn" style="background:#6366f1;color:#fff" onclick="prev()">← Prev</button>
    <button class="btn" style="background:#6366f1;color:#fff" onclick="flip()">Flip (Space)</button>
    <button class="btn" style="background:#6366f1;color:#fff" onclick="next()">Next →</button>
  </div>
  <div class="rat" id="rat" style="display:none">
    <button class="btn" style="background:#ef4444;color:#fff" onclick="rate('again')">1 Again</button>
    <button class="btn" style="background:#f59e0b;color:#fff" onclick="rate('hard')">2 Hard</button>
    <button class="btn" style="background:#10b981;color:#fff" onclick="rate('good')">3 Good</button>
    <button class="btn" style="background:#6366f1;color:#fff" onclick="rate('easy')">4 Easy</button>
  </div>
</div>
<div id="grid"></div>
<div id="score">
  <h2>Session Complete 🎉</h2>
  <div class="sg">
    <div class="sb"><div class="n" id="sa" style="color:#ef4444">0</div><div class="l">Again</div></div>
    <div class="sb"><div class="n" id="sh" style="color:#f59e0b">0</div><div class="l">Hard</div></div>
    <div class="sb"><div class="n" id="sg" style="color:#10b981">0</div><div class="l">Good</div></div>
    <div class="sb"><div class="n" id="se" style="color:#6366f1">0</div><div class="l">Easy</div></div>
  </div>
  <button class="btn" style="background:#6366f1;color:#fff;margin-top:24px" onclick="restart()">Restart</button>
</div>
<script>
const ALL={cards_json};
let deck=[...ALL],cur=0,flipped=false,isGrid=false,ratings={{again:0,hard:0,good:0,easy:0}},rated={{}};
function thtml(c){{const cat=c.category||c.cat||'';const diff=c.difficulty||c.diff||'';return`<span class="tag cat-${{cat.replace('/','_')}}">${{cat}}</span><span class="tag diff-${{diff.replace(' ','-')}}">${{diff}}</span>`;}}
function render(){{
  if(!deck.length){{document.getElementById('ctr').textContent='No cards';return;}}
  const c=deck[cur];
  document.getElementById('ftags').innerHTML=thtml(c);
  document.getElementById('cq').textContent=c.q;
  document.getElementById('ca').textContent=c.a;
  document.getElementById('tip').textContent=(c.examtip||c.tip)?'💡 '+(c.examtip||c.tip):'';
  document.getElementById('inner').classList.remove('flipped');
  document.getElementById('rat').style.display='none';
  flipped=false;
  document.getElementById('pf').style.width=(deck.length?(cur+1)/deck.length*100:0)+'%';
  document.getElementById('ctr').textContent=`Card ${{cur+1}} of ${{deck.length}}`;
}}
function flip(){{flipped=!flipped;document.getElementById('inner').classList.toggle('flipped',flipped);document.getElementById('rat').style.display=flipped?'flex':'none';}}
function next(){{if(cur<deck.length-1){{cur++;render();}}}}
function prev(){{if(cur>0){{cur--;render();}}}}
function rate(r){{rated[cur]=r;ratings[r]=(ratings[r]||0)+1;if(Object.keys(rated).length>=deck.length){{showScore();return;}}next();}}
function showScore(){{document.getElementById('study').style.display='none';document.getElementById('score').style.display='block';document.getElementById('sa').textContent=ratings.again||0;document.getElementById('sh').textContent=ratings.hard||0;document.getElementById('sg').textContent=ratings.good||0;document.getElementById('se').textContent=ratings.easy||0;}}
function restart(){{ratings={{again:0,hard:0,good:0,easy:0}};rated={{}};cur=0;document.getElementById('score').style.display='none';document.getElementById('study').style.display='flex';render();}}
function shuffle(){{for(let i=deck.length-1;i>0;i--){{const j=Math.floor(Math.random()*(i+1));[deck[i],deck[j]]=[deck[j],deck[i]];}}cur=0;render();if(isGrid)renderGrid();}}
function filt(f,btn){{cur=0;document.querySelectorAll('.bf').forEach(b=>b.classList.remove('active'));btn.classList.add('active');if(f==='all')deck=[...ALL];else if(f==='__ef')deck=ALL.filter(c=>(c.difficulty||c.diff)==='Examiner-Favourite');else deck=ALL.filter(c=>(c.category||c.cat)===f);rated={{}};if(isGrid)renderGrid();else render();}}
function toggleMode(){{isGrid=!isGrid;document.getElementById('study').style.display=isGrid?'none':'flex';document.getElementById('grid').style.display=isGrid?'grid':'none';document.getElementById('mbtn').textContent=isGrid?'📖 Study':'☰ Grid';if(isGrid)renderGrid();}}
function renderGrid(){{document.getElementById('grid').innerHTML=deck.map(c=>`<div class="gc" onclick="this.classList.toggle('rev')"><div class="tags">${{thtml(c)}}</div><div class="gq">${{c.q}}</div><div class="ga">${{c.a}}${{(c.examtip||c.tip)?'<div class="tip">💡'+(c.examtip||c.tip)+'</div>':''}}</div></div>`).join('');}}
document.addEventListener('keydown',e=>{{if(e.code==='Space'||e.code==='Enter'){{e.preventDefault();flip();}}else if(e.code==='ArrowRight')next();else if(e.code==='ArrowLeft')prev();else if(e.key==='1')rate('again');else if(e.key==='2')rate('hard');else if(e.key==='3')rate('good');else if(e.key==='4')rate('easy');}});
render();
</script>
</body>
</html>'''


def build_index_html(summaries):
    total = sum(s['count'] for s in summaries)
    cards_html = ""
    for s in summaries:
        cards_html += f'''
    <a href="chapter_{s['num']:03d}.html" class="cc">
      <div class="cn">Chapter {s['num']}</div>
      <div class="ct">{s['title']}</div>
      <div class="cm">Pages {s['start']+1}–{s['end']+1}</div>
      <div class="cs"><span class="st">{s['count']} cards</span><span class="st ef">⭐ {s['ef']} exam</span></div>
    </a>'''
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Greenberg's Handbook of Neurosurgery — Flashcards</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0f172a;color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;padding:28px 20px}}
h1{{font-size:1.7rem;margin-bottom:6px}}
.sub{{color:#94a3b8;margin-bottom:28px;font-size:.9rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}}
.cc{{background:#1e293b;border-radius:12px;padding:18px;border:1px solid #334155;text-decoration:none;color:#f1f5f9;transition:border-color .15s,transform .15s;display:block}}
.cc:hover{{border-color:#6366f1;transform:translateY(-2px)}}
.cn{{font-size:.72rem;color:#6366f1;font-weight:700;text-transform:uppercase;letter-spacing:.05em;margin-bottom:3px}}
.ct{{font-size:.95rem;font-weight:600;margin-bottom:5px;line-height:1.3}}
.cm{{font-size:.75rem;color:#64748b;margin-bottom:8px}}
.cs{{display:flex;gap:7px}}
.st{{font-size:.75rem;background:#334155;padding:2px 8px;border-radius:6px;color:#cbd5e1}}
.ef{{background:#7f1d1d;color:#fca5a5}}
</style>
</head>
<body>
<h1>Greenberg's Handbook of Neurosurgery</h1>
<p class="sub">{SUBJECT} — {total} flashcards across {len(summaries)} chapters</p>
<div class="grid">{cards_html}</div>
</body>
</html>'''


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Loading PDF...")
    reader = PdfReader(PDF_PATH)
    print(f"Total pages: {len(reader.pages)}")

    chapters = get_chapters(reader)
    print(f"Found {len(chapters)} chapters\n")

    # Print chapter list
    for ch in chapters:
        print(f"  Ch {ch['num']:3d}: p{ch['start']+1}-{ch['end']+1}  {ch['title'][:65]}")

    print()

    # Load any existing summaries (for resume)
    index_path = os.path.join(OUTPUT_DIR, "index.html")
    summaries = []
    for ch in chapters:
        json_path = os.path.join(OUTPUT_DIR, f"chapter_{ch['num']:03d}.json")
        if os.path.exists(json_path):
            with open(json_path) as f:
                data = json.load(f)
            ef = sum(1 for c in data if c.get('difficulty') == 'Examiner-Favourite')
            summaries.append({'num': ch['num'], 'title': ch['title'],
                              'start': ch['start'], 'end': ch['end'],
                              'count': len(data), 'ef': ef})

    total_new_cards = 0

    for ch in chapters:
        if ch['num'] < RESUME_FROM:
            print(f"Skipping Ch {ch['num']} (resume from {RESUME_FROM})")
            continue

        json_path = os.path.join(OUTPUT_DIR, f"chapter_{ch['num']:03d}.json")
        html_path = os.path.join(OUTPUT_DIR, f"chapter_{ch['num']:03d}.html")

        pages = ch['end'] - ch['start'] + 1
        print(f"\n{'='*60}")
        print(f"Chapter {ch['num']}: {ch['title']}")
        print(f"Pages {ch['start']+1}–{ch['end']+1} ({pages} pages)")
        print(f"{'='*60}")

        text = extract_text(reader, ch['start'], ch['end'])
        word_count = len(text.split())
        print(f"Extracted {word_count} words")

        if word_count < 50:
            print("  Too little text, skipping.")
            continue

        chunks = chunk_text(text, CHUNK_WORDS, CHUNK_OVERLAP)
        print(f"Split into {len(chunks)} chunks")

        all_cards = []
        for ci, chunk in enumerate(chunks):
            print(f"  Chunk {ci+1}/{len(chunks)}: generating...", end='', flush=True)
            cards = generate_cards(chunk, ch['title'])
            all_cards.extend(cards)
            print(f" {len(cards)} cards (total: {len(all_cards)})")

        if not all_cards:
            print("  No cards generated, skipping.")
            continue

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(all_cards, f, ensure_ascii=False, indent=2)

        html = build_chapter_html(ch['num'], ch['title'], ch['start'], ch['end'], all_cards)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)

        ef = sum(1 for c in all_cards if c.get('difficulty') == 'Examiner-Favourite')
        print(f"  Saved {len(all_cards)} cards ({ef} exam favourites)")
        total_new_cards += len(all_cards)

        summary = {'num': ch['num'], 'title': ch['title'],
                   'start': ch['start'], 'end': ch['end'],
                   'count': len(all_cards), 'ef': ef}
        existing = next((i for i, s in enumerate(summaries) if s['num'] == ch['num']), None)
        if existing is not None:
            summaries[existing] = summary
        else:
            summaries.append(summary)
            summaries.sort(key=lambda x: x['num'])

        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(build_index_html(summaries))

    print(f"\n{'='*60}")
    print(f"COMPLETE — {total_new_cards} new cards generated")
    print(f"Output: {OUTPUT_DIR}")
    print(f"{'='*60}")

    import subprocess
    subprocess.run(['open', index_path])


if __name__ == '__main__':
    main()
