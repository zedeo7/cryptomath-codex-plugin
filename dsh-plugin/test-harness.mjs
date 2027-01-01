// Test harness for the DSH plugin: import apply(), mock ctx, exercise tools.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
const bundle = process.argv[2];
setTimeout(() => { console.error('HARNESS WATCHDOG TIMEOUT'); process.exit(2); }, 45000).unref?.();
console.log('harness start', bundle);
const mod = await import(pathToFileURL(bundle + '/index.js').href);
const defs = new Map();
const ctx = {
  effect(fn) { const d = fn(); return d; },
  tools: { register(def) { assert(!defs.has(def.name), 'duplicate ' + def.name); defs.set(def.name, def); return () => defs.delete(def.name); } },
};
mod.apply(ctx, {});
assert.deepEqual(mod.inject, ['tools']);
console.log('registered', defs.size, [...defs.keys()].join(', '));
assert.equal(defs.size, 15);
const cases = [
  ['cryptomath_about', {}, 'CryptoMath'],
  ['cryptomath_formalize_request', { request: '能否证明这个命题？或者能否反驳它？', goal: 'auto' }, '目标类型：证明'],
  ['cryptomath_sbox_analysis', { sbox: [12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2] }, 'differential uniformity'],
  ['cryptomath_sat_solve', { clauses: [[1,2],[-1,-2]], num_variables: 2 }, 'SAT'],
  ['cryptomath_gf2_poly', { operation: 'inv', a: 'x^7+x^6+x^3+x', modulus: 'x^8+x^4+x^3+x+1' }, 'x'],
  ['cryptomath_guide', {}, 'cryptomath_guide'],
];
for (const [name, args, expected] of cases) {
  const def = defs.get(name);
  assert(def, 'missing ' + name);
  console.log('EXEC', name);
  const controller = new AbortController();
  const value = await def.execute(args, { signal: controller.signal });
  console.log('DONE', name, 'chars=' + value.text.length);
  assert.equal(typeof value.text, 'string');
  assert(value.text.includes(expected), name + ' output missing ' + expected + ': ' + value.text.slice(0, 200));
  const blocks = def.output.render(args, value);
  assert.equal(blocks.length, 1); assert.equal(blocks[0].type, 'text');
  console.log('OK', name, 'chars=' + value.text.length);
}
// invalid arguments should reject through the bridge's error result
await assert.rejects(() => defs.get('cryptomath_sbox_analysis').execute({ sbox: [1,2,3] }, { signal: new AbortController().signal }));
console.log('OK invalid args rejected');
// cancellation should reject
const aborted = new AbortController(); aborted.abort();
await assert.rejects(() => defs.get('cryptomath_sat_solve').execute({ clauses: [[1]] }, { signal: aborted.signal }));
console.log('ALL DSH PLUGIN HARNESS TESTS PASSED');
