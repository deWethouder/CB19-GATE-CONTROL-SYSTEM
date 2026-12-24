// Run from the repository root after building the Tasmota archive.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const vm = require('node:vm');
const archive = 'dist/CB19-Gate.tapp';
const read = name => execFileSync('unzip', ['-p', archive, name], {encoding:'utf8'});

async function verify() {
  const size = fs.statSync(archive).size;
  assert.ok(size < 80 * 1024, 'Check the application size before release');
  new vm.Script(read('hek-taal.js'));
  new vm.Script(read('hek.html').split('<script>')[1].split('</script>')[0]);
  for (const language of ['nl', 'en', 'de']) {
    const file = language + '.json';
    const original = JSON.parse(fs.readFileSync('app/' + file, 'utf8'));
    let data = JSON.parse(read(file));
    if (typeof data === 'string') {
      const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
      data = await new Response(stream).json();
    }
    for (const [key, value] of Object.entries(original)) {
      assert.equal(data[key] ?? key, value, language + ' / ' + key);
    }
  }
  console.log('Compact asset checks passed');
}
verify().catch(error => { console.error(error); process.exitCode = 1; });
