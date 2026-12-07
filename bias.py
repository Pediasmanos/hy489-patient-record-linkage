import csv
import json
import datetime as dt
from link import ROOT, load, truth, cohort
from standardise import date

def bias():
    a,b = load(ROOT/'data')
    t = truth(ROOT/'data/test.csv')

    a,b = cohort(a,b,truth(ROOT/'data/tuning.csv')) # afairoume tous astheneis tou tuning
    pred = truth(ROOT/'outputs/links.csv')

    rows = []
    for side, records, k in [('A',a,0), ('B',b,1)]:
        linked = {p[k] for p in pred}
        known = {p[k] for p in t}
        correct = {p[k] for p in pred&t} # kratame mono ta swsta matches

        def age(r):
            d = date(r['birth_date'])

            if(d):
                n = (dt.date(2026,11,1)-d).days / 365.25
            else:
                n = -1

            if(n<0 or n>115):
                return 'invalid'
            if(n < 40):
                return '0-39'
            if(n<65):
                return '40-64'
            return '65+'

        for dimension,fn in [('age',age), ('sex',lambda r: r['sex'])]:
            for group in sorted({fn(r) for r in records}):
                ids = {r['patient_id'] for r in records if(fn(r)==group)}

                n = len(ids)
                actual = len(ids & known) # pragmatikos arithmos koinwn patients
                rows.append(dict(
                    site=side,
                    dimension=dimension,
                    group=group,
                    total=n,
                    unlinked=n-len(ids&linked),
                    true_shared=actual,
                    missed_true=actual-len(ids&correct),
                    estimated_share=len(ids&linked)/n,
                    true_share=actual/n
                ))

    with (ROOT/'outputs/bias.csv').open('w',newline='') as f: # apothikeusi statistikwn gia kathe omada
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    res ={
        'hospital_test_rows': len(a),
        'estimated_share': len(pred)/len(a),
        'true_share': len(t)/len(a),
        'difference_pp': 100*(len(pred)-len(t))/len(a)
    }

    (ROOT/'outputs/bias.json').write_text(json.dumps(res,indent=2)) #ta synolika apotelesmata
    return res