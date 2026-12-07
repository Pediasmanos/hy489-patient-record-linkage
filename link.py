import csv
import math
import json
import numpy as np

from pathlib import Path
from collections import defaultdict
from functools import lru_cache

import linkage as lecture
from standardise import clean, date, load_names

ROOT = Path(__file__).resolve().parent
FIELDS = lecture.FIELDS

@lru_cache(maxsize=1)
def names():
    return load_names()

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def truth(path):
    return {(r['a_id'], r['b_id']) for r in read(path)}

def load(data):
    a = read(data/'site_a.csv')
    b = read(data/'site_b.csv')

    return a,b

def canon(f, v):
    return names().get((f,v), {v})

def cohort(a, b, excluded):
    ea = {x for x,y in excluded}
    eb = {y for x,y in excluded}

    a = [r for r in a if r['patient_id'] not in ea]
    b = [r for r in b if r['patient_id'] not in eb]

    return a,b

def compare(f, a, b, table=True):
    x = a[f]
    y = b[f]

    if(not x or not y):
        return -1
    if(x == y):
        return 2

    if(f in ('given_name', 'surname')):
        if(table and canon(f,x) & canon(f,y)):
            return 2

        return int(lecture.jaro_winkler(x,y) >= 0.90)

    if(f == 'birth_date'):
        d = date(x)
        e = date(y)

        if(not d or not e):
            return 0

        swapped =(
            d.year == e.year
            and (d.day,d.month) == (e.month,e.day)
        )

        one_difference = sum(c != k for c,k in zip(x,y)) == 1

        matching_parts = sum([
            d.year == e.year,
            d.month == e.month,
            d.day == e.day
        ])

        return int(swapped or one_difference or matching_parts >= 2)
    return 0


def keys(r):
    d = r['birth_date']
    s = r['surname']
    p = r['postcode']
    sex = r['sex']

    if(d):
        yield ('dob',d)
        yield ('year',d[:4])

    if(s):
        for c in canon('surname',s):
            yield ('surname', c[:3])

    if(p and sex):
        yield ('postcode_sex',p,sex)

    for f in ('phone', 'amka'):
        if(r[f]):
            yield (f,r[f])


def prepare(a, b):
    a = {r['patient_id']: clean(r) for r in a}
    b = {r['patient_id']: clean(r) for r in b}

    idx = defaultdict(set)

    for bid,r in b.items():
        for k in keys(r):
            idx[k].add(bid)

    pairs = []

    for aid,r in a.items():
        candidates = set()

        for k in keys(r):
            candidates.update(idx[k])

        for bid in candidates:
            pairs.append((aid,bid))

    pairs.sort()
    comparisons = []

    for i,j in pairs:
        row = []

        for f in FIELDS:
            row.append(compare(f,a[i],b[j]))

        comparisons.append(row)

    X = np.array(comparisons, dtype=np.int8)
    return a,b,pairs,X


def fit(X):
    m = np.tile([0.08, 0.12, 0.80], (len(FIELDS),1)) # arxikes pithanotites gia matches
    u = np.tile([0.85, 0.10, 0.05], (len(FIELDS),1)) # antistoixa gia non matches
    p = 0.02

    for iteration in range(200):
        s = log_lr(X,m,u) + math.log(p/(1-p)) # E-step, ypologismos pithanotitwn
        z = 1 / (1 + np.exp(-np.clip(s,-700,700)))

        nm = np.empty_like(m) # M-step, ananeosi ton pithanotitwn
        nu = np.empty_like(u)

        for j in range(len(FIELDS)):
            for k in range(3):
                mask = X[:,j] == k

                nm[j,k] = z[mask].sum() + 0.5
                nu[j,k] = (1-z[mask]).sum() + 0.5

        nm /= nm.sum(axis=1, keepdims=True)
        nu /= nu.sum(axis=1, keepdims=True)

        np_ = z.mean()

        delta = max(
            abs(nm-m).max(),
            abs(nu-u).max(),
            abs(np_-p)
        ) # elegxos gia to an exei sygklisi o algorithmos

        m = nm
        u = nu
        p = np_

        if(delta < 1e-7):
            break

    return m,u,p,iteration+1


def log_lr(X,m,u):
    s = np.zeros(len(X))

    for j in range(X.shape[1]):
        valid = X[:,j] >= 0

        s[valid] += np.log( m[j,X[valid,j]] / u[j,X[valid,j]])
    return s


def scored(pairs, X, m, u):
    scores = log_lr(X,m,u)/math.log(2)
    result = []

    for s,(a,b) in zip(scores,pairs):
        result.append((float(s),a,b))

    return result


def metrics(pred,t):
    tp,fp,fn,p,r,f = lecture.evaluate(pred,t)

    return {
        'tp': tp,
        'fp': fp,
        'fn': fn,
        'precision': p,
        'recall': r,
        'f1': f }


def select(sc, t):
    opts = []

    for h in np.arange(-10,61,0.5):
        pred = lecture.best_one_to_one(sc,h)
        v = metrics(pred,t)

        if(v['precision'] >= 0.90):
            opts.append((v['recall'],v['precision'],h))
    if(not opts):
        return max(s for s,a,b in sc) + 1

    return float(max(opts)[2])


def baseline(a,b,t):
    u = lecture.estimate_u(a,b)
    w = lecture.weights(lecture.M_DEFAULT,u)

    candidates = lecture.candidates(a,b)
    sc = lecture.score_all(a,b,candidates,w)

    pred = lecture.best_one_to_one(sc,8)

    return metrics(pred,t)


def run(data=ROOT/'data', out=ROOT/'outputs', frozen=None):
    a,b = load(data)

    tune = truth(data/'tuning.csv')
    test = truth(data/'test.csv')

    at,bt = cohort(a,b,test) # xorismos ta dedomena gia tuning
    av,bv = cohort(a,b,tune) # kai gia testing

    ca,cb,pt,xt = prepare(at,bt) # ta dedomena tou tuning

    if(frozen is None):
        m,u,p,it = fit(xt)
    else:
        m,u,p,it = frozen[:4]

    st = scored(pt,xt,m,u) # ypologismos ton scores gia to tuning

    if(frozen is None):
        upper = select(st,tune)
    else:
        upper = frozen[4]

    lower = upper - 6

    aa,bb,pv,xv = prepare(av,bv) # etoimasia ton dedomenwn tou test
    sv = scored(pv,xv,m,u) # ypologismos ton antistoixwn scores

    pred = set(lecture.best_one_to_one(sv,upper))

    raw = set()
    review = 0

    for s,i,j in sv:
        if(s >= upper):
            raw.add((i,j))

        if(lower <= s < upper):
            review += 1

    blocking = { # statistika gia to blocking
        'tune_pairs': len(pt),
        'test_pairs': len(pv),
        'tune_recall': len(set(pt) & tune)/len(tune),
        'test_recall': len(set(pv) & test)/len(test)
    }

    name_agreement = {} # sygkrisi ton onomaton prin kai meta tin xrhsh tou pinaka onomaton

    for f in ['given_name','surname']:
        before = 0
        after = 0

        for i,j in tune:
            if(compare(f,ca[i],cb[j],False) == 2):
                before += 1

            if(compare(f,ca[i],cb[j]) == 2):
                after += 1

        name_agreement[f] = {
            'before': before,
            'after': after
        }

    result = { # ola ta apotelesmata se ena dictionary
        'baseline': baseline(av,bv,test),
        'improved': metrics(pred,test),
        'raw': metrics(raw,test),
        'assignment_removed': len(raw-pred),
        'upper': upper,
        'lower': lower,
        'review_candidates': review,
        'blocking': blocking,
        'em_iterations': it,
        'match_prior': float(p),
        'm': m.tolist(),
        'u': u.tolist(),
        'name_agreement': name_agreement
    }

    out.mkdir(exist_ok=True, parents=True) # dimiourgia tou fakelou outputs an den yparxei idi

    (out/'linkage.json').write_text(
        json.dumps(result,indent=2)
    ) # apothikeusi ton apotelesmatwn se json file

    with (out/'links.csv').open('w',newline='') as f: # apothikeusi twn zevgariawn patients pou eginan match
        w = csv.writer(f)
        w.writerow(['a_id','b_id'])
        w.writerows(sorted(pred))

    return result, (m,u,p,it,upper), av,bv,test,pred