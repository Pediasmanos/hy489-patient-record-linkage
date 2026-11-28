from contextlib import redirect_stdout
from pathlib import Path
from quality import profile

ROOT = Path(__file__).resolve().parent

def make_profile():
    output = ROOT / 'outputs' / 'profiling.txt'
    output.parent.mkdir(exist_ok=True)
    with output.open('w', encoding='utf-8') as file:
        with redirect_stdout(file):
            profile(str(ROOT /'data' / 'site_a.csv'), 'data/site_a.csv')
            profile(str(ROOT /'data' / 'site_b.csv'), 'data/site_b.csv')
    return output

#make_profile() #test