from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from test_snes_base import diagnostic_rom
import io,wave
with TemporaryDirectory() as temp, sync_playwright() as p:
    root=Path(temp)
    (root/'Lab cartridge.sfc').write_bytes(diagnostic_rom())
    b=p.chromium.launch(channel='msedge')
    page=b.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(Path('Nintendo Playstation.html').resolve().as_uri())
    page.wait_for_function("deck?.flips>2")
    page.set_input_files('#library-picker',root)
    page.fill('#library-search','cartridge')
    assert page.locator('#library-list option').count()==1
    page.fill('#library-search','unmatched')
    assert page.is_disabled('#library-boot')
    page.fill('#library-search','cartridge')
    page.locator('#library-list').press('Enter')
    page.wait_for_function('cartridge && frameCount>2')
    page.click('#reset')
    page.wait_for_function('cartridge && frameCount>2')
    buf=io.BytesIO()
    with wave.open(buf,'wb') as wav:
        wav.setparams((2,2,44100,0,'NONE','not compressed'))
        wav.writeframes(bytes(176400))
    page.set_input_files('#music-picker',{'name':'Test.wav','mimeType':'audio/wav','buffer':buf.getvalue()})
    page.wait_for_function("document.querySelector('#music-output').duration===1 && paused")
    page.click('#music-stop')
    page.set_input_files('#music-picker',{'name':'Test.cdda','mimeType':'application/octet-stream','buffer':bytes(2352*75)})
    page.wait_for_function("document.querySelector('#music-output').duration===1 && paused")
    page.select_option('#tray',index=6)
    page.wait_for_function('deck?.flips>2 && !cartridge')
    assert page.is_hidden('#music-output')
    assert not errors,errors
    print('PASS library boot, reset, audio, and SNES-CD return')
