import json
d = json.load(open('_board.json', encoding='utf-8'))
bt = d['bradley_terry']
floor = 500
topk = sorted(bt, key=lambda k: -bt[k])[:6]
print('candidate pool (top-6 by fitted skill):')
for t in topk:
    print('   ', bt[t], t)

# margin[C][O] from C's perspective, only resolvable pairs
margins = {}
def put(a, b, m):
    margins.setdefault(a, {})[b] = m
for p in d['pairs']:
    mm = p.get('mean_margin_left_minus_right')
    if mm is None:
        continue
    if not p.get('resolvable_by_this_panel', True):
        continue
    a, b = p['vs']
    put(a, b, mm)
    put(b, a, -mm)

pool = set(topk)
# opponents = any node that >=2 pool candidates have a resolvable pair vs
from collections import defaultdict
per_opp = defaultdict(dict)  # O -> {C: margin}
for C in topk:
    for O, m in margins.get(C, {}).items():
        if O in pool:
            continue
        per_opp[O][C] = m
opp_with_divergence = {O: cd for O, cd in per_opp.items() if len(cd) >= 2}
print(f'opponents total: {len(per_opp)}; with >=2 pool candidates measured: {len(opp_with_divergence)}')

# best single fixed package = pool candidate maximizing average margin over common opponents
common = [O for O, cd in per_opp.items() if len(cd) >= 2]
if not common:
    print('G0: UNQUANTIFIED — no opponent has 2+ pool candidates measured; board too sparse'); raise SystemExit
avg = {C: (sum(per_opp[O][C] for O in common if C in per_opp[O]) / max(1, sum(C in per_opp[O] for O in common))) for C in topk}
best_single = max(avg, key=lambda C: avg[C])
print(f'best single fixed package: {best_single} (avg margin {avg[best_single]:.0f})')

# oracle per opponent = max_C margin; gain over best_single on opponents where best_single also measured
gains = []
for O in common:
    cd = per_opp[O]
    if best_single in cd:
        oracle = max(cd.values())
        g = oracle - cd[best_single]
        gains.append((O, oracle, cd[best_single], g, len(cd)))
mean_gain = sum(g[3] for g in gains) / len(gains) if gains else 0
worst = sorted(gains, key=lambda t: -t[3])[:5]
print(f'oracle-selection mean gain per round over {len(gains)} opponents: {mean_gain:.0f} coins')
print('largest per-opponent gains (O, oracle, best_single, gain, ncand):')
for w in worst:
    print(f'   {w[0][:34]:34} oracle={w[1]:8.0f} best={w[2]:8.0f} gain={w[3]:8.0f} n={w[4]}')
print(f'CLEARS_2000_BAR = {mean_gain >= 2000}  (mean oracle gain {mean_gain:.0f})')
print('note: candidates are OSS reproductions; only the selection LOGIC would be self-research.')
