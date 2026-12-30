'use strict';
const assert = require('node:assert/strict');
const { decide, sanitizeParam } = require('../assets/vampire-survivors/compatibility.js');

const cases = [
  ['steam', 'steam', 'supported'],
  ['ms', 'xbox', 'supported'],
  ['ps4', 'ps5', 'supported'],
  ['steam', 'ms', 'unsupported'],
  ['steam', 'ps5', 'unsupported'],
  ['xbox', 'ps5', 'unsupported'],
  ['switch', 'steam', 'unsupported'],
  ['epic', 'steam', 'unknown'],
  ['epic', 'epic', 'unknown'],
  ['other', 'ps4', 'unknown'],
  ['mobile', 'mobile', 'unsupported'],
  ['demo', 'steam', 'unsupported'],
  ['', 'steam', 'choose'],
];
for (const [a, b, state] of cases) {
  assert.equal(decide(a, b).state, state, a + ' / ' + b);
  assert.equal(decide(b, a).state, state, 'symmetric ' + a + ' / ' + b);
}

// URL query-param sanitization (including hostile quote/script inputs)
assert.equal(sanitizeParam('Steam '), 'steam');
assert.equal(sanitizeParam('PS5'), 'ps5');
assert.equal(sanitizeParam('"'), '');
assert.equal(sanitizeParam('<script>'), '');
assert.equal(sanitizeParam('not-a-store'), '');
assert.equal(sanitizeParam(null), '');

console.log('PASS: documented pairs, same-PC different stores, unknown storefronts, mobile/demo exclusions, symmetric results, and URL param sanitization.');
