import hashlib, hmac, secrets, json, csv
from collections import Counter
from link import ROOT, load, truth, cohort, metrics, lecture
from standardise import clean

BITS = 512
K = 12


def bloom(value, key):
    if not value: return 0
    text = '^' + value + '$'
    bits = 0
    for i in range(len(text) - 1):
        digest = hmac.new(key, text[i:i + 2].encode(), hashlib.sha256).digest()
        for j in range(K):
            bits |= 1 << (int.from_bytes(digest[2 * j:2 * j + 2], 'big') % BITS)
    return bits


def dice(a, b): return 2 * (a & b).bit_count() / (a.bit_count() + b.bit_count()) if a and b else None


def encode(rows, key):
    return {r['patient_id']: tuple(bloom(clean(r)[f], key) for f in ('given_name', 'surname', 'birth_date')) for r in rows}


def scores(a, b):
    out = []
    for i, x in a.items():
        for j, y in b.items():
            d = [dice(v, w) for v, w in zip(x, y)]
            if any(v is None for v in d): continue
            out.append((.30 * d[0] + .35 * d[1] + .35 * d[2], i, j))
    return sorted(out, reverse=True)


def assign(sc, h):
    a = set()
    b = set()
    out = set()
    for s, i, j in sc:
        if s < h: break
        if i not in a and j not in b: out.add((i, j));a.add(i);b.add(j)
    return out


def attack(encoded, reference, actual):
    freq = Counter(v[0] for v in encoded.values())
    prior = Counter(clean(r)['given_name'] for r in reference)
    guesses = dict(zip(sorted(freq, key=lambda x: (-freq[x], x)), sorted(prior, key=lambda x: (-prior[x], x))))
    correct = sum(guesses.get(encoded[r['patient_id']][0]) == clean(r)['given_name'] for r in actual)
    return {'correct_rows': correct, 'total_rows': len(actual), 'fraction': correct / len(actual), 'distinct_guesses': len(guesses)}


def run():
    a, b = load(ROOT / 'data')
    t = truth(ROOT / 'data/tuning.csv')
    v = truth(ROOT / 'data/test.csv')
    at, bt = cohort(a, b, v)
    av, bv = cohort(a, b, t)
    key = hashlib.sha256(b'HY489 synthetic demo only key').digest() # to key einai mono gia to demo
    st = scores(encode(at, key), encode(bt, key))
    options = []
    for k in range(40, 101):
        h = k / 100
        m = metrics(assign(st, h), t)
        if m['precision'] >= .90: options.append((m['recall'], m['precision'], h))
    h = max(options)[2] if options else 1.01
    eb = encode(bv, key)
    pred = assign(scores(encode(av, key), eb), h)
    res = {'threshold': h, 'test': metrics(pred, v), 'frequency_attack': attack(eb, at, bv)}
    (ROOT / 'outputs/pprl.json').write_text(json.dumps(res, indent=2))
    return res
