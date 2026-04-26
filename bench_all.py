import csv
import argparse
from dataclasses import dataclass
import numpy as np
import subprocess
import sys
import stat_parser as sp
import yaml
import plotter as pltr

class Args:
  pass
@dataclass
class Result:
  workload: str
  data: sp.Gem5Result

parser = argparse.ArgumentParser(
                    prog='All bencher',
                    description='Runs run.py script with multiple different bp and cache policies',
                    epilog='benches'
                    )

parser.add_argument('--bp-file')
parser.add_argument('--cache-policy-file')
parser.add_argument('--bp-only')
parser.add_argument('--cache-sizes-file')
parser.add_argument('--history-sizes-file')
parser.add_argument('--workloads')

args = Args()
parser.parse_args(namespace=args)

bps=[]
with open(args.bp_file, 'r') as bp_file:
  bps_raw = csv.reader(bp_file, delimiter=',')
  for row in bps_raw:
      bps += row

cache_policies=[]
with open(args.cache_policy_file, 'r') as cache_policies_file:
  cache_policies_raw = csv.reader(cache_policies_file, delimiter=',')
  for row in cache_policies_raw:
      cache_policies += row

wklds=[]
with open(args.workloads, 'r') as w_file:
  wklds_raw = csv.reader(w_file, delimiter=',')
  for row in wklds_raw:
    wklds += row

c_sizes=[]
with open(args.cache_sizes_file, 'r') as cs_file:
  csizes_raw = csv.reader(cs_file, delimiter=',')
  for row in csizes_raw:
    c_sizes += row

h_sizes=[]
with open(args.history_sizes_file, 'r') as hs_file:
  hsizes_raw = csv.reader(hs_file, delimiter=',')
  for row in hsizes_raw:
    h_sizes += row

print("Got params:")
print(bps)
print(cache_policies)

print("Running on worklods:")
print(wklds)

print("Running benchmarks on predictors")

display_flags_for_cache_policies = ["ipc", "cmr", "avg_miss_latency"]
display_flags_for_bp = ["ipc", "flush_per_1000", "mpki"]

for wkld in wklds:
  best_cache_policy = ''
  best_bp = ''
  best_bp_ipc = 0
  best_cache_policy_ipc = 0

  bp_results = np.array([], dtype=sp.Gem5Stats)
  for predictor in bps:
    subprocess.run([
    './gem5/build/RISCV/gem5.opt',
    'run.py', 
    wkld, 
    '--branch-predictor=' + predictor])
    res = sp.parse_gem5('m5out/stats.txt', 'm5out/config.ini')
    print(res.stats)
    bp_results = np.append(bp_results, res.stats)
    with open(wkld + 'BP' + predictor + '.txt', 'w') as dump:
      yaml.dump(res, dump, default_flow_style=False)
    if res.stats.ipc > best_bp_ipc:
      best_bp_ipc = res.stats.ipc
      best_bp = predictor
  pltr.plot_stats_grouped_bars(bp_results, bps, wkld + '_BP', display_flags_for_bp)

  hs_results = np.array([], dtype=sp.Gem5Stats)
  for hsize in h_sizes:
    subprocess.run([
    './gem5/build/RISCV/gem5.opt',
    'run.py', 
    wkld, 
    '--history-size=' + hsize, '--branch-predictor=' + best_bp])
    res = sp.parse_gem5('m5out/stats.txt', 'm5out/config.ini')
    print(res.stats)
    hs_results = np.append(hs_results, res.stats)
    with open(wkld + 'bestBP' + best_bp + '.txt', 'w') as dump:
      yaml.dump(res, dump, default_flow_style=False)
  pltr.plot_stats_grouped_bars(hs_results, h_sizes, wkld + '_best_BP', display_flags_for_bp)

  if args.bp_only == 0:
    policy_results = np.array([], dtype=sp.Gem5Stats)
    for policy in cache_policies:
      subprocess.run([
      './gem5/build/RISCV/gem5.opt',
      'run.py', 
      wkld, 
      '--cache-policy=' + policy])
      res = sp.parse_gem5('m5out/stats.txt', 'm5out/config.ini')
      print(res.stats)
      policy_results = np.append(policy_results, res.stats)
      with open(wkld + 'RP' + policy + '.txt', 'w') as dump:
        yaml.dump(res, dump, default_flow_style=False)
      if res.stats.ipc > best_cache_policy_ipc:
        best_cache_policy_ipc = res.stats.ipc
        best_cache_policy = policy
    pltr.plot_stats_grouped_bars(policy_results, cache_policies, wkld + '_RP', display_flags_for_cache_policies)

    cs_results = np.array([], dtype=sp.Gem5Stats)
    for csize in c_sizes:
      subprocess.run([
      './gem5/build/RISCV/gem5.opt',
      'run.py', 
      wkld, 
      '--cache-size=' + csize, '--cache-policy=' + best_cache_policy])
      res = sp.parse_gem5('m5out/stats.txt', 'm5out/config.ini')
      print(res.stats)
      cs_results = np.append(cs_results, res.stats)
      with open(wkld + 'bestRP' + best_cache_policy + '.txt', 'w') as dump:
        yaml.dump(res, dump, default_flow_style=False)
    pltr.plot_stats_grouped_bars(cs_results, c_sizes, wkld + '_best_RP', display_flags_for_cache_policies)
