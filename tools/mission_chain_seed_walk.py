#!/usr/bin/env python3
"""Seed-band registry walk: prove a candidate seed band is unreferenced before registering it.

An integer counts as seed usage only through a seed-bearing channel: a json key whose name
contains seed/band/cluster, a string of the shape "NNNNNN-NNNNNN", a sentence naming the number next
to the word seed, or a {"lo": ..., "hi": ...} band object. Raw six-digit data values (cash, episode
ids, float tails) are not seed usage and must not block registration; that false positive was the
defect of the first version of this tool.

A second false positive of the same class: Kaggle writes a real episode seed as a nine-digit number,
and matching six or seven digits anywhere inside that value reported seeds the band never used. Every
digit run is read as a whole token now, so a longer number cannot register as its own prefix.

The third gap, fixed here, was the opposite direction and the dangerous one. The tool is named for the
central ledger at ``LEDGER`` and used to read that file like any other json, so it missed the two
blocks a person actually consults: ``do_not_reuse`` holds strings like "1200000-1200031" under a key
that contains no seed or band in its name, and the per-card allocation rows write their bands as
{"lo": ..., "hi": ...}. Both are read explicitly now, which is what keeps a card from being handed a
band that a decided card already played and then calling the result unseen validation.
"""
import glob
import json
import re
import sys

SEED_KEY = re.compile(r'seed|band|cluster', re.I)
RANGE_TEXT = re.compile(r'(?<!\d)(\d{6,7})\s*[-–]\s*(\d{6,7})(?!\d)')
LEDGER_RANGE_TEXT = re.compile(r'(?<!\d)(\d{1,9})\s*[-–]\s*(\d{1,9})(?!\d)')
KEYED_NUMBER = re.compile(
    r'"[^"]*(?:seed|band|cluster)[^"]*"\s*:\s*("[^"]*"|\[[^\]]*\]|[\d.]+)', re.I)
WHOLE_NUMBER = re.compile(r'(?<!\d)\d{6,7}(?!\d)')
LEDGER = 'src/agent/experiments/prereg/seed_registry.json'


def _record_range(low, high, candidate, hits, source):
    for seed in range(low, high + 1):
        if seed in candidate:
            hits[seed] = source


def harvest(node, candidate, hits, source):
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and SEED_KEY.search(key):
                collect(value, candidate, hits, '%s:%s' % (source, key))
            harvest(value, candidate, hits, source)
    elif isinstance(node, list):
        for item in node:
            harvest(item, candidate, hits, source)


def collect(value, candidate, hits, source):
    if isinstance(value, bool):
        return
    if isinstance(value, int) and value in candidate:
        hits[value] = source
    elif isinstance(value, float) and value.is_integer() and int(value) in candidate:
        hits[int(value)] = source
    elif isinstance(value, list):
        for item in value:
            collect(item, candidate, hits, source)
    elif isinstance(value, dict):
        low, high = value.get('lo'), value.get('hi')
        band = isinstance(low, int) and isinstance(high, int) and not isinstance(low, bool)
        if band:
            _record_range(low, high, candidate, hits, source + ' (lo-hi band)')
        for key, item in value.items():
            if band and key in ('lo', 'hi'):
                # the two bounds are the band's own ends, not two separate seeds to attribute
                continue
            collect(item, candidate, hits, source)
    elif isinstance(value, str):
        for match in RANGE_TEXT.finditer(value):
            _record_range(int(match.group(1)), int(match.group(2)), candidate, hits, source)


def read_ledger(path, candidate, hits):
    """Every band the central ledger states, in whichever shape the ledger happens to use."""
    try:
        document = json.loads(open(path, encoding='utf-8').read())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return hits
    stack = [document]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            low, high = node.get('lo'), node.get('hi')
            if isinstance(low, int) and isinstance(high, int) and not isinstance(low, bool):
                _record_range(low, high, candidate, hits, '%s (ledger allocation)' % path)
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
        elif isinstance(node, str):
            for match in LEDGER_RANGE_TEXT.finditer(node):
                low, high = int(match.group(1)), int(match.group(2))
                if high >= low and high - low <= 200000:
                    _record_range(low, high, candidate, hits, '%s (do_not_reuse)' % path)
    return hits


def scan(paths, candidate, ledger=LEDGER):
    """Read every file twice: as parsed json through seed keys, and as text through keyed numbers."""
    hits = {}
    for path in sorted(set(paths)):
        try:
            text = open(path, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        try:
            harvest(json.loads(text), candidate, hits, path)
        except json.JSONDecodeError:
            pass
        for match in KEYED_NUMBER.finditer(text):
            for number in WHOLE_NUMBER.findall(match.group(1)):
                if int(number) in candidate:
                    hits[int(number)] = path + ' (keyed text)'
    if candidate:
        read_ledger(ledger, candidate, hits)
    return hits


def main():
    low = int(sys.argv[1]) if len(sys.argv) > 1 else 800000
    high = int(sys.argv[2]) if len(sys.argv) > 2 else 800047
    candidate = set(range(low, high + 1))
    paths = (glob.glob('src/agent/experiments/**/*.json', recursive=True)
             + glob.glob('replay_catalog/**/*.json', recursive=True)
             + glob.glob('src/agent/experiments/prereg/*.json', recursive=True))
    hits = scan(paths, candidate)
    print(json.dumps({
        'kind': 'seed_band_registry_walk',
        'candidate_range': [low, high],
        'files_scanned': len(set(paths)),
        'ledger_read': LEDGER,
        'used_in_candidate_band': {str(seed): source for seed, source in sorted(hits.items())},
        'band_clean': not hits,
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
