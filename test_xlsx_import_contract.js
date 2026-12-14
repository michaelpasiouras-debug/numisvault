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

// 4. Fractional face values become the real denomination; the description wins.
{
  const a = html.indexOf('const IMPORT_SUBUNITS='), b = html.indexOf('];', a) + 2;
  assert.ok(a > 0, 'IMPORT_SUBUNITS missing');
  const c2 = {};
  vm.createContext(c2);
  vm.runInContext(grab('normalizeHeader') + html.slice(a, b).replace('const ', 'var ') + grab('importSubunitDenomination'), c2);
  const f = (...x) => c2.importSubunitDenomination(...x);
  assert.strictEqual(f('0.1', 'Δραχμή', '10 Λεπτά 1850 Μεταχειρισμένο'), '10 λεπτά');
  assert.strictEqual(f('0,05', 'ευρώ', '5 λεπτά Γαλλίας 1999'), '5 λεπτά');
  assert.strictEqual(f('0.01', 'ευρώ', '1 λεπτό 2012 proof'), '1 λεπτό');
  assert.strictEqual(f('0.5', 'Δραχμή', '1/2 δραχμή 1834 Όθωνας'), '1/2 Δραχμή');
  assert.strictEqual(f('0.25', 'δολλάριο', '1/4 δολλάριο Αμερικής 2006'), '1/4 δολλάριο');
  assert.strictEqual(f('0.25', 'δολλάριο', 'ΗΠΑ 25 σεντς 2007-S'), '25 cents');
  assert.strictEqual(f('0.1', 'δηνάριο', '10 πάρα Γιουγκοσλαβίας 1978'), '10 para');
  assert.strictEqual(f('0.91', 'δολλάριο', 'Σειρά 0,91 δολλάρια'), null, 'non-standard values are not guessed');
  assert.strictEqual(f('2', 'δραχμή', '2 δραχμές'), null, 'whole units unchanged');
}

// 5. Empty quantity (or 0) in an OWNED sheet with a quantity column = 0 pieces,
//    and it survives export -> re-import. Rows elsewhere still default to 1.
assert.ok(html.includes("if(ownedQtyColumn&&(qRaw===''||q===0))c.quantity=0;"), 'owned blank/0 quantity must import as 0');
assert.ok(html.includes("else c.quantity=Number.isFinite(q)&&q>0?q:1;"), 'other rows default to 1');

// 6. An empty APP_Αναμονή template does not hide the user's own orders sheet,
//    while empty Wishlist/Sold templates still block auto-detection.
assert.ok(html.includes("if(imported.length===before&&status==='PENDING')auxFound[status]=null;"),
  'empty pending template must not block a filled orders sheet');

console.log('xlsx import contract: OK');
