import random, csv
from pathlib import Path
import gen_sites
from split import split
from link import ROOT, run


def stress(frozen):
    data = ROOT / 'stress_data'
    data.mkdir(exist_ok=True)
    old_out, old_seed = gen_sites.OUT, gen_sites.SEED
    try:
        gen_sites.OUT = str(data)
        gen_sites.SEED = 490
        gen_sites.main()
    finally:
        gen_sites.OUT, gen_sites.SEED = old_out, old_seed
    p = data / 'site_b.csv'
    rng = random.Random(491)
    with p.open() as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for field in ('phone', 'amka', 'postcode'):
            if rng.random() < .30: r[field] = ''
        if rng.random() < .25: r['given_name'] = gen_sites.typo(rng, r['given_name'])
        if rng.random() < .25: r['surname'] = gen_sites.typo(rng, r['surname'])
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    split(data)
    return run(data, ROOT / 'outputs/stress', frozen)[0]
