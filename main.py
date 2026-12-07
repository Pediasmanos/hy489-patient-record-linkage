from split import split
from profiling import make_profile as run_profile
from standardise import build_names
from link import run as run_linkage
from pprl import run as run_privacy
from bias import bias as run_bias
from stress import stress

# Execute the project in dependency order.
split()
run_profile()
build_names()

result, frozen_model, *_ = run_linkage()
print('Main:', result['improved'])

print('Privacy:', run_privacy())
print('Bias:', run_bias())
print('Stress:', stress(frozen_model)['improved'])
