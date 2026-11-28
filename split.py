import csv
import random
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def split(data=ROOT/'data'):
    with (data/'truth.csv').open() as f:
        pairs = list(csv.DictReader(f))

    random.Random(5486).shuffle(pairs)  # anakateuv zevgaria apo to truth.csv me random seed to 5486

    middle = len(pairs)//2

    tuning = pairs[:middle]
    test = pairs[middle:]

    with (data/'tuning.csv').open('w', newline='') as f:   #xwrizw to truth.csv se 2 arxeia,
        w = csv.DictWriter(f, fieldnames=['a_id', 'b_id'])
        w.writeheader()
        w.writerows(tuning)

    with (data/'test.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['a_id', 'b_id'])
        w.writeheader()
        w.writerows(test)

    #print('done')


#split()  test tis split