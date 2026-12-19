"""Exercise the Snes9x ABI offline with a generated 65C816 cartridge."""
import argparse
from pathlib import Path
import struct
import tempfile

from playwright.sync_api import sync_playwright

from snes_build import snes_script


def diagnostic_rom(region=1):
    # LoROM, NTSC by default, with 4 KiB of battery-backed cartridge RAM.
    rom = bytearray([0xEA]) * 32768
    code = bytearray()
    labels = {}
    branches = []

    def emit(*values):
        code.extend(values)

    def label(name):
        labels[name] = len(code)

    def branch(op, name):
        emit(op, 0)
        branches.append((len(code) - 1, name))

    def immediate(value):
        emit(0xA9, value)

    def load(address):
        emit(0xAD, address & 255, address >> 8)

    def store(address):
        emit(0x8D, address & 255, address >> 8)

    def zero(address):
        emit(0x9C, address & 255, address >> 8)

    emit(0x78, 0xD8)  # SEI / CLD
    immediate(0x80)
    store(0x2100)
    zero(0x212C)  # Disable layers. The visible color comes from CGRAM entry 0.
    immediate(0x0F)
    store(0x2100)
    immediate(0x5A)
    emit(0x8F, 0x00, 0x00, 0x70)  # Store a known marker in cartridge SRAM.
    label("wait_vblank")
    load(0x4212)
    branch(0x10, "wait_vblank")  # BPL
    immediate(1)
    store(0x4016)
    zero(0x4016)
    load(0x4016)
    emit(0x29, 1)
    branch(0xD0, "button_pressed")
    zero(0x2121)
    immediate(0x1F)
    store(0x2122)
    zero(0x2122)
    branch(0x80, "wait_display")
    label("button_pressed")
    zero(0x2121)
    immediate(0xE0)
    store(0x2122)
    immediate(0x03)
    store(0x2122)
    label("wait_display")
    load(0x4212)
    branch(0x30, "wait_display")  # BMI
    branch(0x80, "wait_vblank")
    for pos, name in branches:
        code[pos] = (labels[name] - pos - 1) & 255

    rom[:len(code)] = code
    rom[0x7FB0:] = bytes(0x50)
    rom[0x7FC0:0x7FD5] = b"PTS SNES CORE TEST   "
    rom[0x7FD5:0x7FDC] = bytes([0x20, 0x02, 5, 2, region, 0, 0])
    struct.pack_into("<HH", rom, 0x7FDC, 0xFFFF, 0)
    struct.pack_into("<H", rom, 0x7FFC, 0x8000)
    checksum = sum(rom) & 0xFFFF
    struct.pack_into("<HH", rom, 0x7FDC, checksum ^ 0xFFFF, checksum)
    return rom


def run(engine):
    with tempfile.TemporaryDirectory() as work:
        html = Path(work) / "core.html"
        html.write_text("<!doctype html><script>" + snes_script() + "</script>", encoding="utf-8")
        with sync_playwright() as playwright:
            browser = (
                playwright.chromium.launch(channel="msedge", headless=True)
                if engine == "edge" else playwright.firefox.launch(headless=True)
            )
            page = browser.new_page(offline=True)
            page.goto(html.as_uri())
            result = page.evaluate(
                """async ({rom, pal}) => {
                  const cart = await SnesBase.load(new Uint8Array(rom));
                  const capture = () => {
                    const {width, height, pixels} = cart.video();
                    const center = (Math.floor(height / 2) * width + Math.floor(width / 2)) * 4;
                    return [width, height, [...pixels.slice(center, center + 4)]];
                  };
                  for (let i = 0; i < 4; ++i) cart.tick();
                  const red = capture();
                  const sram = cart.readSave();
                  const original = sram[0];
                  sram[0] = 0x37;
                  const loaded = cart.writeSave(sram) && cart.readSave()[0] === 0x37;
                  for (let i = 0; i < 4; ++i) cart.tick([1]);
                  const green = capture();
                  const samples = cart.audio().length;
                  cart.reset();
                  for (let i = 0; i < 4; ++i) cart.tick();
                  const afterReset = capture();
                  // Check PAL clock and support for 512-byte-headered cartridges.
                  const headered = new Uint8Array(512 + pal.length);
                  headered.set(pal, 512);
                  const palCart = await SnesBase.load(headered);
                  palCart.tick();
                  return {red, green, original, loaded, samples, afterReset,
                          title: cart.title, ntsc: cart.fps, pal: palCart.fps};
                }""",
                {"rom": list(diagnostic_rom()), "pal": list(diagnostic_rom(2))},
            )
            browser.close()
    assert result["title"] == "PTS SNES CORE TEST", result
    assert 60 < result["ntsc"] < 61 and 49 < result["pal"] < 51, result
    assert result["original"] == 0x5A and result["loaded"], result
    assert result["samples"] > 0, result
    assert result["red"] == result["afterReset"], result
    red = result["red"][2]
    green = result["green"][2]
    assert red[0] > 200 and red[1] == red[2] == 0, result
    assert green[1] > 200 and green[0] == green[2] == 0, result
    print(engine, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("edge", "firefox"), default="edge")
    run(parser.parse_args().engine)
