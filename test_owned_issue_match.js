// "Possible match in your collection": Thermopylae must match the Greek-language
// row of the same issue and never the Thrace coins of the same year.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('index.html','utf8');
const slice=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
const issues=JSON.parse(fs.readFileSync('coin_issue_database.json','utf8')).issues
 .filter(i=>i.country_code==='GR'&&i.denomination_value===2&&i.year===2020);
assert.equal(issues.length,2);
const row=(id,variant)=>({id,status:'OWNED',year:'2020',denomination:'2 ευρώ',country:'Ελλάδα',variant});
const ctx=vm.createContext({parseCoinText:s=>({denom:'2 euro',country:'Greece',variant:''}),coins:[
 row('1323','σε blister BU - 100 χρόνια από την ενοποίηση της Θράκης'),row('1200','ένωση Θράκης ακυκλοφόρητο'),
 row('1187','2500η επέτειος - Μάχη των Θερμοπυλών'),row('9','ακυκλοφόρητο')]});
vm.runInContext(slice('function normLite(','function renderOwnedBox('),ctx);
const t={country:'Greece',denom:'2 euro',year:'2020',variant:''};
const run=raw=>ctx.checkOwnCollection(t,raw,issues).map(x=>`${x.coin.id}:${x.matchType}`).join(' ');
assert.equal(run('Greece 2 Euro Thermopylae 2020'),'1187:exact 9:possible');
assert.equal(run('Griechenland 2 Euro 2020 Thrakien'),'1323:exact 1200:exact 9:possible');
assert.equal(run('Greece 2 euro 2020'),'1323:possible 1200:possible 1187:possible 9:possible');
console.log('owned issue match: OK');
