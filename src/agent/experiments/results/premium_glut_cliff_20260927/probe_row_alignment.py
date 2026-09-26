"""Which board row is the pre-phase inventory the commits were priced from?

The cash recorder labels a commit with `observation.step + 1`. If that label points at the row
whose observation is the RESULT of the phase, the pre-phase board value lives one row earlier.
This probe reprices every recorded unit at each candidate offset and reports the mismatch count,
so the alignment is measured instead of assumed.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import window_ceiling as ceiling

path = pathlib.Path(sys.argv[1])
replay_dict = ceiling.load_episode(path)
environment, rows = ceiling.replay_recorded(replay_dict)
board = ceiling.board_path(replay_dict)
events = {}
for index, (step, seat, operation, item, coins, committed) in enumerate(rows):
    if committed and item and str(item) in ceiling.ITEMS:
        events.setdefault(int(step), []).append((index, seat, str(operation), str(item),
                                                 float(coins)))
for offset in (-2, -1, 0, 1, 2):
    checked = bad = 0
    worst = []
    for row, batch_rows in sorted(events.items()):
        source = row + offset
        if not 0 <= source < len(board["WOOL"]):
            continue
        running = {item: board[item][source] for item in ceiling.ITEMS}
        for _i, _seat, operation, item, coins in sorted(batch_rows):
            if operation == "SELL":
                quoted = ceiling.price(item, running[item])
                checked += 1
                if abs(quoted - coins) > 1:
                    bad += 1
                    if len(worst) < 3:
                        worst.append((row, item, coins, quoted))
                if quoted > ceiling.FLOOR:
                    running[item] += 1
            elif operation == "BUY_PRODUCT":
                running[item] -= 1
    print("offset %+d  units %d  mismatched %d  %s" % (offset, checked, bad, worst))
