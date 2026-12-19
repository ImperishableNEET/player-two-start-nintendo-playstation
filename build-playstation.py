from pathlib import Path
root = Path(__file__).resolve().parent
source = (root/'SNES-CD.html').read_text(encoding='utf8')
source = source.replace('<h1>SUPER NINTENDO <i>CD</i></h1>', '<h1>NINTENDO <i>PLAYSTATION</i></h1>',1)
import re
source = re.sub(r'<title>[^<]*</title>', '<title>Nintendo Playstation · Player Two Start</title>',source,count=1)
source = source.replace('</header>', """</header>
<div class="related"><a href="Compatibility/Report.html">Compatibility lab</a>
<a href="https://imperishableneet.github.io/player-two-start-snes-cd/">SNES-CD</a>
<a href="https://imperishableneet.github.io/player-two-start-ultra-nintendo/">Ultra Nintendo</a>
<a href="https://github.com/ImperishableNEET/player-two-start-nintendo-playstation">Source and offline kit</a></div>""",1)
source = source.replace('</style>', """ 
.related{display:flex;gap:18px;flex-wrap:wrap;margin:0 0 20px;font-size:14px}
#library-search,#library-list{box-sizing:border-box;width:100%;padding:8px;margin-bottom:10px}
#library-list{font-weight:400}
#library-boot{width:100%}
#library-boot:disabled{opacity:.55}
#music-title{overflow-wrap:anywhere}
aside,section>*{min-width:0}
@media(min-width:831px){#screen{position:sticky;top:12px}}
</style>""",1)
panel = """
<article id="media-library">
<b>Cartridge library</b>
<p>Choose a folder of extracted cartridges to browse locally.</p>
<nav><button id="library-folder">Choose folder</button><button id="single-cart">Open cartridge</button></nav>
<input id="library-picker" type="file" webkitdirectory multiple hidden>
<p><input id="library-search" type="search" placeholder="Filter cartridges" aria-label="Filter cartridges"></p>
<select id="library-list" size="5" aria-label="Local cartridges"></select>
<button id="library-boot" disabled>Boot selected cartridge</button>
<p id="library-status" role="status">No folder selected</p>
</article>
<article><b>Music player</b>
<nav><button id="music-open">Open audio tracks</button><button id="music-stop" disabled>Stop music</button></nav>
<input id="music-picker" type="file" accept="audio/*,.cdda,.raw" multiple hidden>
<p id="music-title" role="status"></p>
<audio id="music-output" controls hidden style="width:100%"></audio></article>
"""
source = source.replace('<article><b>Controller ports</b>', panel+'<article><b>Controller ports</b>',1)
script = r"""
let library = [], selectedFiles = [], selectionVersion = 0;
const libraryList = $('library-list');
function filterLibrary() {
  const term = $('library-search').value.toLowerCase();
  selectedFiles = library.filter(file => file.webkitRelativePath.toLowerCase().includes(term));
  const options = document.createDocumentFragment();
  selectedFiles.forEach((file, i) => {
    const option = new Option(file.name, i);
    option.title = file.webkitRelativePath;
    options.append(option);
  });
  libraryList.replaceChildren(options);
  $('library-boot').disabled = !selectedFiles.length;
  $('library-status').textContent = selectedFiles.length + ' of ' + library.length + ' cartridges';
  if (selectedFiles.length) libraryList.selectedIndex = 0;
}
$('single-cart').onclick = () => $('cartfile').click();
$('library-folder').onclick = () => $('library-picker').click();
$('library-picker').onchange = event => {
  selectionVersion++;
  library = Array.from(event.target.files).filter(file => /\.(sfc|smc)$/i.test(file.name))
    .sort((a,b) => a.webkitRelativePath.localeCompare(b.webkitRelativePath));
  event.target.value = '';
  filterLibrary();
};
$('library-search').oninput = filterLibrary;
async function bootLibrary() {
  const file = selectedFiles[libraryList.selectedIndex];
  if (!file) return;
  stopMusic();
  const version = ++selectionVersion;
  const mounted = mountVersion;
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (version === selectionVersion && mounted === mountVersion) {
      await mountCartridge(bytes,file.name);
      if (version === selectionVersion) $('library-boot').blur();
    }
  } catch (error) { $('library-status').textContent = error.message; }
}
$('library-boot').onclick = bootLibrary;
libraryList.ondblclick = bootLibrary;
const music = $('music-output');
let queue = [], musicUrl;
function stopMusic() {
  music.pause();
  music.removeAttribute('src');
  music.load();
  if (musicUrl) URL.revokeObjectURL(musicUrl);
  musicUrl = null;
  queue = [];
  music.hidden = true;
  $('music-stop').disabled = true;
  $('music-title').textContent = '';
}
async function nextTrack() {
  const file = queue.shift();
  if (!file) { stopMusic(); return; }
  if (musicUrl) URL.revokeObjectURL(musicUrl);
  let source = file;
  if (/\.(cdda|raw)$/i.test(file.name)) {
    if (!file.size || file.size % 2352 || file.size > 846720000) {
      stopMusic();
      $('music-title').textContent = 'Expected 2352-byte CD audio sectors';
      return;
    }
    const wav = new DataView(new ArrayBuffer(44));
    for (const [offset, label] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']]) {
      for (let i=0; i<label.length; i++) wav.setUint8(offset+i,label.charCodeAt(i));
    }
    for (const [offset, value] of [[4,file.size+36],[16,16],[24,44100],[28,176400],[40,file.size]]) {
      wav.setUint32(offset,value,true);
    }
    for (const [offset, value] of [[20,1],[22,2],[32,4],[34,16]]) wav.setUint16(offset,value,true);
    source = new Blob([wav,file],{type:'audio/wav'});
  }
  musicUrl = URL.createObjectURL(source);
  music.src = musicUrl;
  music.hidden = false;
  $('music-stop').disabled = false;
  $('music-title').textContent = file.name;
  try { await music.play(); } catch { $('music-title').textContent = file.name + ' · Press Play'; }
}
$('music-open').onclick = () => $('music-picker').click();
$('music-stop').onclick = stopMusic;
$('music-picker').onchange = event => {
  const files = Array.from(event.target.files);
  event.target.value = '';
  if (!files.length) return;
  stopMusic();
  pause(true);
  queue = files;
  nextTrack();
};
music.onended = nextTrack;
music.onplay = () => pause(true);
$('tray').addEventListener('change', () => {
  selectionVersion++;
  if (musicUrl) stopMusic();
});
libraryList.addEventListener('keydown', e => {
  if (e.key === 'Enter') {
    e.preventDefault();
    e.stopPropagation();
    if (!e.repeat) bootLibrary();
  }
});
document.addEventListener('click', event => {
  if (event.target.closest('#library-boot,#single-cart,#tray,#start,#reset,#pause,#open-disc')) {
    if (event.target.id !== 'library-boot') selectionVersion++;
    if (musicUrl) stopMusic();
  }
});
document.addEventListener('keydown', event => {
  if (!musicUrl || event.target.closest('input,select,audio,button')) return;
  if (event.code === 'Enter' || event.code === 'Space') stopMusic();
}, true);
window.addEventListener('pagehide', stopMusic);
"""
marker = '</script></html>'
assert source.count(marker) == 1 and 'id="media-library"' in source
source = source.replace(marker, '\n'+script+marker)
(root/'Nintendo Playstation.html').write_text(source,encoding='utf8')
