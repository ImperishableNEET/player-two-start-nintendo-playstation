const fs = require('node:fs');
const {performance} = require('node:perf_hooks');
global.createSnes9xModule = require('../snes-vendor/snes9x.js');
global.getSnesVendorBytes = () => fs.readFileSync(require.resolve('../snes-vendor/snes9x.wasm'));
const {SnesBase} = require('../snes-base.js');
async function test(file) {
  const start = performance.now();
  let result = {file};
  try {
    const core = await SnesBase.load(fs.readFileSync(file));
    let visible = 0, distinct = new Set(), audio = false;
    for (let frame = 1; frame <= 360; frame++) {
      core.tick();
      if (frame % 15) continue;
      const {width, height, pixels} = core.video();
      const first = pixels[0] | pixels[1] << 8 | pixels[2] << 16;
      let changed = false, fingerprint = 0;
      for (let i = 0; i < pixels.length; i += 4) {
        const rgb = pixels[i] | pixels[i+1] << 8 | pixels[i+2] << 16;
        changed ||= rgb !== first;
        fingerprint = Math.imul(fingerprint, 31) + rgb | 0;
      }
      if (width && height && changed) {
        visible++;
        result.firstVideo ??= frame;
      }
      distinct.add(fingerprint);
      audio ||= core.audio().some(x => x !== 0);
      Object.assign(result, {title:core.title, width, height, fps:core.fps});
      result.frames = frame;
      if (frame >= 120 && visible) break;
    }
    Object.assign(result, {status:visible ? 'video observed' : 'uniform screen', visible, distinct:distinct.size, audio});
  } catch(error) {
    Object.assign(result, {status:'error', error:String(error)});
  }
  result.ms = Math.round(performance.now()-start);
  console.log(JSON.stringify(result));
}
(async () => {
  for (const path of JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))) await test(path);
})();
