import csv, re, datetime as dt, unicodedata
from pathlib import Path
from collections import defaultdict
from gen_sites import MALE_NAMES,FEMALE_NAMES,SURNAMES
ROOT=Path(__file__).resolve().parent

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s or '').lower() if c.isascii() and c.isalnum())

def build_names():
    rows = []
    for formal, variants in MALE_NAMES + FEMALE_NAMES:
        for v in [formal] + variants:
            rows.append(('given_name', norm(v), norm(formal), 'course gen_sites.py name lists'))
    for m,f,vs in SURNAMES:
        for v in {m, f, *vs, *(v[:-1] for v in vs if v.endswith('s'))}:
            rows.append(('surname', norm(v), norm(m), 'course gen_sites.py surname lists and feminine variant rule'))
    with (ROOT/'names.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['field', 'variant', 'canonical', 'source'])
        w.writerows(sorted(set(rows)))

def load_names():
    d = defaultdict(set)
    with (ROOT/'names.csv').open() as f:
        for r in csv.DictReader(f):
            d[r['field'], r['variant']].add(r['canonical'])
    return d

def date(s):
    try: return dt.date.fromisoformat(s)
    except (ValueError, TypeError): return None

def clean(r):
    x = dict(r)
    for f in ['given_name', 'surname']: x[f] = norm(r.get(f))
    for f in ['phone', 'postcode', 'amka']: x[f] = re.sub(r'\D', '', r.get(f, '') or '')
    for f,n in [('phone', 10),('postcode', 5),('amka', 11)]:
        if len(x[f]) != n: x[f] = ''
    d = date(r.get('birth_date'))
    x['birth_date'] = d.isoformat() if d else ''
    x['sex'] = r.get('sex', '').strip().upper()
    x['sex'] = x['sex'] if x['sex'] in ('M','F') else ''
    x['amka_concordant'] = bool(d and x['amka'] and x['amka'][:6] == d.strftime('%d%m%y'))
    return x

#build_names() #test