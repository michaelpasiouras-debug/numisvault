# Usage: python scripts/golden_set_bench.py my_collection.xlsx [out.json]
# Private benchmark: reads a collection workbook (sheets Φύλλο1/Παραγγελίες,
# columns Περιγραφή, Χώρα, Έτος, Ον,Αξία, Νόμισμα) and reports how the resolver
# does. Keep real collections OUT of this public repository.
"""Golden-set benchmark: run the resolver offline over a real collection workbook.
Uses only identity fields (description, country, year, face value, currency family);
no prices, vendors, codes or notes leave the workbook."""
import os, sys, json, re, collections, openpyxl
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from coin_identity_resolver import resolve_coin_identity, canonical_country_name
import numisvault_backend as b

XL = sys.argv[1]
wb = openpyxl.load_workbook(XL, data_only=True)

def rows(sheet):
    ws = wb[sheet]; it = ws.iter_rows(values_only=True); hdr = next(it)
    for r in it:
        d = dict(zip(hdr, r))
        desc = str(d.get('Περιγραφή') or '').strip()
        if not desc: continue
        yield {'sheet': sheet, 'family': str(d.get('Νόμισμα') or '').strip(), 'country': str(d.get('Χώρα') or '').strip(),
               'year': d.get('Έτος'), 'face': d.get('Ον,Αξία'), 'desc': ' '.join(desc.split())}

items = list(rows('Φύλλο1')) + list(rows('Παραγγελίες'))
# de-duplicate identical identity rows (same coin listed twice)
seen = set(); uniq = []
for it in items:
    k = (it['desc'].lower(), it['country'], str(it['year']), str(it['face']))
    if k in seen: continue
    seen.add(k); uniq.append(it)

def fnum(x):
    try: return float(str(x).replace(',', '.'))
    except Exception: return None

def expected(it):
    cc = None
    if it['country']:
        name = canonical_country_name(it['country'])
        cc = name
    y = fnum(it['year']); y = int(y) if y and y > 0 else None
    return cc, y, fnum(it['face'])

def denom_ok(best, face):
    if face is None: return None
    v = best.get('denomination_value')
    if v is None: return False
    v = float(v)
    if abs(v - face) < 1e-6: return True
    if best.get('denomination_label') and abs(v / 100 - face) < 1e-6: return True
    return False

out = []
for mode in ('desc', 'desc+country'):
    for it in uniq:
        q = it['desc']
        if mode == 'desc+country' and it['country'] and it['country'].lower() not in q.lower():
            q = f"{it['country']} {q}"
        r = resolve_coin_identity(q); best = r.get('best') or {}
        exp_c, exp_y, exp_face = expected(it)
        got_c = best.get('country')
        res = {'mode': mode, 'sheet': it['sheet'], 'query': q, 'status': r.get('status'),
               'exp_country': exp_c, 'got_country': got_c, 'exp_year': exp_y, 'got_year': best.get('year'),
               'exp_face': exp_face, 'got_value': best.get('denomination_value'), 'got_label': best.get('denomination_label'),
               'got_currency': best.get('currency_code')}
        cok = (exp_c is None) or (got_c is not None and exp_c and got_c.lower() == exp_c.lower())
        yok = (exp_y is None) or (best.get('year') == exp_y)
        dok = denom_ok(best, exp_face)
        res['country_ok'], res['year_ok'], res['denom_ok'] = cok, yok, dok
        st = r.get('status')
        if st == 'resolved':
            res['verdict'] = 'CORRECT' if (cok and yok and dok is not False) else 'WRONG'
        elif st == 'review':
            res['verdict'] = 'REVIEW'
        else:
            res['verdict'] = 'NO_MATCH'
        # metal coverage from the curated local catalogue (offline; no DB, no Numista)
        spec = None
        if st == 'resolved' and best.get('country') and best.get('denomination_value') is not None:
            coin = {'country': best.get('country'), 'countryEN': best.get('country'),
                    'denom': best.get('denomination_label') or f"{best['denomination_value']:g} {best.get('currency') or ''}",
                    'year': best.get('year') or ''}
            try: spec = b.local_coin_spec_match(coin)
            except Exception: spec = None
        res['local_spec'] = bool(spec and (spec.get('composition') or spec.get('weight_g')))
        res['spec_composition'] = (spec or {}).get('composition')
        out.append(res)

json.dump(out, open((sys.argv[2] if len(sys.argv) > 2 else 'golden_results.json'), 'w'), ensure_ascii=False, indent=1)
for mode in ('desc', 'desc+country'):
    rs = [x for x in out if x['mode'] == mode]
    c = collections.Counter(x['verdict'] for x in rs)
    spec = sum(1 for x in rs if x['local_spec'])
    print(f"{mode:14} n={len(rs)}  " + '  '.join(f"{k}={v} ({100*v/len(rs):.0f}%)" for k, v in c.most_common()) + f"  local_spec={spec}")
