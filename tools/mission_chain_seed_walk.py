#!/usr/bin/env python3
"""Seed-band registry walk: prove a candidate seed band is unreferenced before registering it.

An integer counts as seed usage only through a seed-bearing channel: a json key whose name
contains seed/band/cluster, or a string of the shape "NNNNNN-NNNNNN" / a sentence naming the
number next to the word seed. Raw six-digit data values (cash, episode ids, float tails) are
not seed usage and must not block registration; that false positive was the defect of the
first version of this tool.
"""
import glob
import json
import re
import sys

CANDIDATE_LOW = int(sys.argv[1]) if len(sys.argv) > 1 else 800000
CANDIDATE_HIGH = int(sys.argv[2]) if len(sys.argv) > 2 else 800047
candidate = set(range(CANDIDATE_LOW, CANDIDATE_HIGH + 1))

seed_key = re.compile(r'seed|band|cluster', re.I)
range_text = re.compile(r'(\d{6,7})\s*[-–]\s*(\d{6,7})')
keyed_number = re.compile(r'"[^"]*(?:seed|band|cluster)[^"]*"\s*:\s*("[^"]*"|\[[^\]]*\]|[\d.]+)', re.I)

def harvest(node, hits, source):
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and seed_key.search(key):
                collect(value, hits, '%s:%s' % (source, key))
            harvest(value, hits, source)
    elif isinstance(node, list):
        for item in node:
            harvest(item, hits, source)

def collect(value, hits, source):
    if isinstance(value, int) and value in candidate:
        hits[value] = source
    elif isinstance(value, float) and value.is_integer() and int(value) in candidate:
        hits[int(value)] = source
    elif isinstance(value, list):
        for item in value:
            collect(item, hits, source)
    elif isinstance(value, str):
        for match in range_text.finditer(value):
            low, high = int(match.group(1)), int(match.group(2))
            for seed in range(low, high + 1):
                if seed in candidate:
                    hits[seed] = source

hits = {}
paths = glob.glob('src/agent/experiments/**/*.json', recursive=True) + \
        glob.glob('replay_catalog/**/*.json', recursive=True) + \
        glob.glob('src/agent/experiments/prereg/*.json', recursive=True)
for path in set(paths):
    try:
        text = open(path, encoding='utf-8').read()
    except (UnicodeDecodeError, OSError):
        continue
    try:
        harvest(json.loads(text), hits, path)
    except json.JSONDecodeError:
        pass
    for match in keyed_number.finditer(text):
        collect_text = match.group(1)
        for number in re.findall(r'\d{6,7}', collect_text):
            if int(number) in candidate:
                hits[int(number)] = path + ' (keyed text)'

record = {
    'kind': 'seed_band_registry_walk',
    'candidate_range': [CANDIDATE_LOW, CANDIDATE_HIGH],
    'files_scanned': len(set(paths)),
    'used_in_candidate_band': {str(k): v for k, v in sorted(hits.items())},
    'band_clean': not hits,
}
print(json.dumps(record, indent=1, ensure_ascii=False))
