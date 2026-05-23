#!/usr/bin/env python3
"""Save chapter HTML + JSON. Cards passed as JSON on stdin."""
import json, sys, os

OUTPUT_DIR = "/Users/ish/Documents/AI Playground/flashcard-generator /Greenberg\u2019s Handbook of Neurosurgery flashcards"
SUBJECT = "Neurosurgery (Greenberg\u2019s Handbook)"

def build_html(ch_num, ch_title, start_page, end_page, cards):
    ef = sum(1 for c in cards if (c.get('difficulty') or c.get('diff','')) == 'Examiner-Favourite')
    cj = json.dumps(cards, ensure_ascii=False)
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
  <h1>Chapter {ch_num}: {ch_title}<span class="badge">⭐ {ef} Exam Favourites</span></h1>
  <div class="meta">Pages {start_page}–{end_page} &nbsp;|&nbsp; {len(cards)} cards &nbsp;|&nbsp; {SUBJECT}</div>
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
const ALL={cj};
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

def update_index(summaries):
    total = sum(s['count'] for s in summaries)
    cards_html = ""
    for s in summaries:
        cards_html += f'''
    <a href="chapter_{s['num']:03d}.html" class="cc">
      <div class="cn">Chapter {s['num']}</div>
      <div class="ct">{s['title']}</div>
      <div class="cm">Pages {s['start']}–{s['end']}</div>
      <div class="cs"><span class="st">{s['count']} cards</span><span class="st ef">⭐ {s['ef']} exam</span></div>
    </a>'''
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Greenberg's Handbook — Flashcards</title>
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
    with open(os.path.join(OUTPUT_DIR, 'index.html'), 'w') as f:
        f.write(html)

if __name__ == '__main__':
    data = json.load(sys.stdin)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    ch = data['num']
    cards = data['cards']
    title = data['title']
    start = data['start']
    end = data['end']

    json_path = os.path.join(OUTPUT_DIR, f"chapter_{ch:03d}.json")
    html_path = os.path.join(OUTPUT_DIR, f"chapter_{ch:03d}.html")

    with open(json_path, 'w') as f:
        json.dump(cards, f, ensure_ascii=False, indent=2)
    with open(html_path, 'w') as f:
        f.write(build_html(ch, title, start, end, cards))
    print(f"Saved chapter_{ch:03d}: {len(cards)} cards")

    # Update index from all existing JSON files
    summaries = []
    for fname in sorted(os.listdir(OUTPUT_DIR)):
        if fname.startswith('chapter_') and fname.endswith('.json'):
            num = int(fname[8:11])
            with open(os.path.join(OUTPUT_DIR, fname)) as f:
                cdata = json.load(f)
            ef = sum(1 for c in cdata if (c.get('difficulty') or c.get('diff','')) == 'Examiner-Favourite')
            # Find title from html
            html_f = os.path.join(OUTPUT_DIR, fname.replace('.json','.html'))
            t = fname
            if os.path.exists(html_f):
                import re
                with open(html_f) as hf:
                    m = re.search(r'Chapter \d+: (.+?)<span', hf.read())
                    if m: t = m.group(1).strip()
            summaries.append({'num': num, 'title': t, 'start': '?', 'end': '?', 'count': len(cdata), 'ef': ef})
    update_index(summaries)
    print(f"Index updated with {len(summaries)} chapters")
