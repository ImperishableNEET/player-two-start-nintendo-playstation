# Nintendo Playstation and SNES compatibility lab

[Open Nintendo Playstation](https://imperishableneet.github.io/player-two-start-nintendo-playstation/) · [Explore the compatibility report](https://imperishableneet.github.io/player-two-start-nintendo-playstation/Compatibility/Report.html) · [Offline release](https://github.com/ImperishableNEET/player-two-start-nintendo-playstation/releases/latest)

A fan implementation of the integrated cartridge and CD console imagined in RySenkari and Nivek’s [Player Two Start](https://www.alternatehistory.com/forum/threads/player-two-start-an-snes-cd-timeline.280151/). It combines the [SNES-CD emulator](https://github.com/ImperishableNEET/player-two-start-snes-cd) with a local cartridge library and music player. See also [Ultra Nintendo](https://imperishableneet.github.io/player-two-start-ultra-nintendo/).

## Play

Open Nintendo Playstation.html in a desktop browser. The console starts with the H.A.N.D.S. Asset Check demo. Use the tray for other built-in discs or Open disc for a .ptscd image. Choose folder indexes extracted .sfc and .smc files for this session. Search, then double-click a title or select it and press Enter. Open cartridge loads one file directly.

Use arrows, X/Z/C/V for B/Y/A/X, A/D for shoulders, Enter for Start and right Shift for Select. Space pauses. Browser storage holds cartridge SRAM and disc saves when available. A change of browser or origin can change which saves are accessible.

Open audio tracks accepts browser audio and .raw or .cdda tracks containing 2352-byte CD audio sectors with stereo little-endian 16-bit samples at 44.1 kHz. Playback pauses the console.

## Read the scan

Search titles or select a file to match its exact SHA-256 in the browser. File bytes stay on your device. The published report includes image basenames, hashes and observations. All cartridge images for testing come from the operator's local collection.

The worker creates a fresh Snes9x instance per distinct image and runs 120 frames without input. Every 15 frames it checks all RGB pixels for a nonuniform picture and samples the audio buffer. If the screen stays uniform it continues until the first nonuniform sample or frame 360. A logo or an error screen can count as visible. Uniform screens are inconclusive, especially for broadcast software loaded without a base cartridge. Timing is measured in emulated frames. Full gameplay, controller response and long-term saves require separate checks.

## Reproduce locally

Install Python 3.11+, Node 22+ and 7-Zip with 7z on PATH. From the project root run these commands with a directory containing your .7z archives. Allow temporary disk space for extracted candidates.

~~~sh
python Compatibility/run.py "/path/to/archive-folder"
python Compatibility/report.py
~~~

The runner considers .sfc, .smc, .bs and .st candidates. It groups exact duplicates, cleans up extracted files and writes local observations to Compatibility/results.jsonl. The report generator replaces Compatibility/Report.html. Its default mode includes local alias paths. Use --public to reduce the report to basenames and observations before sharing. Review filenames before publication.

Run python build-playstation.py to regenerate the player from the included SNES-CD.html. For a smoke test install Python Playwright and Edge, then run python test-playstation.py. The test uses a generated diagnostic cartridge.

The Snes9x core is provided under its personal, noncommercial terms. See [core provenance](snes-vendor/README.md), [license](snes-vendor/LICENSE), LICENSE-N32 and LICENSE-FS32. This project is unaffiliated with the story authors and hardware manufacturers.
