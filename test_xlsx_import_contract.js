// Contract: the collection import/export UI stays wired up.
// The 23 Aug 2026 upload silently dropped importXLSX and every header-button
// handler; nothing failed, the buttons simply did nothing for months.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync(__dirname + '/index.html', 'utf8');

// 1. Every header/settings button with an id in the page has a handler.
for (const id of ['importBtn', 'fileInput', 'exportBtn', 'saveBackBtn', 'resetBtn', 'saveSettings', 'testConnBtn']) {
  assert.ok(html.includes(`id="${id}"`), `${id} element missing`);
  const wired = new RegExp(`\\$\\('${id}'\\)\\.(onclick|onchange)\\s*=`).test(html);
  assert.ok(wired, `${id} has no handler`);
}
for (const fn of ['async function importXLSX', 'async function loadWorkbookFromArrayBuffer', 'function importAnalyzeSheet', 'function buildWorkbook']) {
  assert.ok(html.includes(fn), `${fn} missing`);
}

// 2. Header matching: partial matches must align with whole words.
const grab = name => {
  const start = html.indexOf(`function ${name}(`);
  assert.ok(start >= 0, name + ' not found');
  let depth = 0, i = html.indexOf('{', start);
  for (; i < html.length; i++) {
    if (html[i] === '{') depth++;
    else if (html[i] === '}' && --depth === 0) break;
  }
  return html.slice(start, i + 1);
};
const ctx = {};
vm.createContext(ctx);
vm.runInContext(grab('normalizeHeader') + '\n' + grab('headerMatchScore'), ctx);
const vendorAliases = ['vendor', 'seller', 'shop', 'dealer', 'πωλητής / κατάστημα', 'πωλητής', 'κατάστημα'];
assert.strictEqual(ctx.headerMatchScore('Vendora', vendorAliases), 0, '"Vendora" must not map to vendor');
assert.strictEqual(ctx.headerMatchScore('Vendor', vendorAliases), 1);
assert.ok(ctx.headerMatchScore('Πωλητής / Κατάστημα', vendorAliases) >= 0.7);
assert.ok(ctx.headerMatchScore('Coin vendor', vendorAliases) >= 0.7);

// 3. A 0 year is treated as unknown, falling back to the description only.
assert.ok(/Number\(c\.year\)===0\)c\.year=\(c\.variant\?importParsed\(c\.variant\)\.year/.test(html),
  'year 0 must not be parsed from unrelated cells such as item codes');

console.log('xlsx import contract: OK');
