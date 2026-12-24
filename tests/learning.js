// Exercise the actual browser script embedded in the Berry driver. No ESP required.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('gate.be', 'utf8');
const script = source.match(/<script>(.*?inleren-data.*?)<\/script>/)[1];

async function run(offline) {
  const fields = {}, queue = [];
  let calls = 0;
  vm.runInNewContext(script, {
    document: {getElementById: id => fields[id] ??= {hidden:true}},
    AbortController, clearTimeout, window: {},
    setTimeout(fn, delay) { if (delay !== 4000) queue.push(fn); },
    async fetch(url, options) {
      assert.equal(url, '/inleren-data');
      assert.equal(options.cache, 'no-store');
      calls++;
      if (offline) throw Error('offline');
      return {ok:true, json:async () => ({
        busy:calls < 7, active:calls < 8, wait:calls === 7,
        status:'SYSTEM LEARN COMPLETE',
        event:calls < 7 ? 'PedLearnStart' : 'LearnComplete'
      })};
    }
  });
  while (queue.length) {
    assert.equal(queue.length, 1);
    assert.ok(calls < 10);
    await queue.shift()();
    if (!offline) assert.equal(fields.lbuttons.hidden, calls < 7);
  }
  assert.equal(calls, offline ? 4 : 8);
  assert.equal(fields.lback.hidden, false);
  if (!offline) assert.equal(fields.lev.textContent, 'LearnComplete');
}
Promise.all([run(false),run(true)]).then(() => console.log('Learning UI checks passed'));
