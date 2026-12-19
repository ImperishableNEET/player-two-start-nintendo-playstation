from pathlib import Path
from collections import Counter
import json, sys
root=Path(__file__).resolve().parent
rows=[json.loads(line) for line in (root/'results.jsonl').read_text(encoding='utf8').splitlines()]
if '--public' in sys.argv:
    for row in rows:
        row['file']=Path(row['file']).name
        row['aliases']=[row['file']]
        row.pop('title',None)
        row.pop('ms',None)
        if row.get('error'):
            row['error']='Outside cartridge size range' if '32 KiB' in row['error'] else 'Core rejected image'
rows.sort(key=lambda row:row['file'].casefold())
counts=Counter(row['status'] for row in rows)
print(len(rows),sum(len(row['aliases']) for row in rows),dict(counts))
data=json.dumps(rows,ensure_ascii=True).replace('<','\\u003c')
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>SNES cartridge compatibility lab</title>
<style>
body{font:16px system-ui;background:#141522;color:#ececf3;margin:3rem auto;padding:0 1rem;max-width:1100px}
a{color:#87e1d2}nav{line-height:2}body{padding-bottom:3rem}
@media(max-width:650px){body{margin-top:1rem}td,th{font-size:13px;padding:4px}table{table-layout:fixed}th:first-child{width:32%}}
input,select,button{font:inherit;padding:.5rem} table{width:100%;border-collapse:collapse;margin:1rem 0}
th,td{text-align:left;border-bottom:1px solid #48495b;padding:.55rem;overflow-wrap:anywhere} small{color:#c6c6d5}
</style>
<nav><a href="../Nintendo%20Playstation.html">Nintendo Playstation</a> · <a href="https://imperishableneet.github.io/player-two-start-snes-cd/">SNES-CD</a> · <a href="https://imperishableneet.github.io/player-two-start-ultra-nintendo/">Ultra Nintendo</a></nav>
<h1>SNES cartridge compatibility lab</h1><p id=summary></p>
<p>Each image ran without input for 120 frames, with up to 360 frames for slow starts. Video and audio were sampled every 15 frames. Uniform screens are inconclusive. Broadcast images used no base cartridge. Gameplay requires separate testing.</p>
<input id=search type=search placeholder="Search title or SHA-256" aria-label="Search games">
<select id=status aria-label="Status"><option value="">All results</option></select>
<p><label>Match a local image by SHA-256 <input type=file id=match accept=".sfc,.smc,.bs,.st"></label></p>
<p id=count></p>
<table><thead><tr><th>Cartridge</th><th>Observation</th><th>Video mode</th><th>Audio</th><th>First video frame</th></tr></thead><tbody></tbody></table>
<button id=prev>Previous</button> <button id=next>Next</button>
<script>
const rows=DATA, pageSize=100
const get=id=>document.getElementById(id)
const statuses=[...new Set(rows.map(r=>r.status))]
for(const s of statuses)get('status').add(new Option(s,s))
get('summary').textContent=rows.length.toLocaleString()+' unique images · '+statuses.map(s=>rows.filter(r=>r.status===s).length+' '+s).join(' · ')
let page=0
function render(){
 const q=get('search').value.trim().toLowerCase(), s=get('status').value
 const results=rows.filter(r=>(!s||r.status===s)&&(!q||[r.sha256,r.title,...r.aliases].some(v=>v?.toLowerCase().includes(q))))
 get('count').textContent=results.length+' results · page '+(page+1)+' of '+Math.max(1,Math.ceil(results.length/pageSize))
 const tbody=document.querySelector('tbody')
 tbody.replaceChildren()
 for(const r of results.slice(page*pageSize,(page+1)*pageSize)){
  const tr=tbody.insertRow()
  for(const v of [r.file.split('/').at(-1),r.status,r.width?r.width+' × '+r.height+' @ '+r.fps.toFixed(2)+' Hz':'—',r.audio?'Detected':'—',r.firstVideo??'—'])tr.insertCell().textContent=v
  if(r.error)tr.cells[1].textContent=r.error
  tr.title=[r.sha256,r.title,r.error,...r.aliases].filter(Boolean).join('\n')
 }
 get('prev').disabled=!page
 get('next').disabled=(page+1)*pageSize>=results.length
}
get('search').oninput=get('status').onchange=()=>{page=0;render()}
get('match').onchange=async event=>{
 const file=event.target.files[0]
 if(!file)return
 const hash=await crypto.subtle.digest('SHA-256',await file.arrayBuffer())
 get('search').value=Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,'0')).join('')
 get('status').value=''
 page=0
 render()
}
get('prev').onclick=()=>{page--;render()}
get('next').onclick=()=>{page++;render()}
render()
</script>"""
(root/'Report.html').write_text(html.replace('DATA',data).replace(".join('\n')",".join('\\n')"),encoding='utf8')
