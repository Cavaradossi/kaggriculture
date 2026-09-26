"""Read window_ceiling episode records and report the parts the funding decision needs."""
import json
import statistics
import sys

PLAN_NAMES = ("front", "back", "best_row", "guarded", "guarded_at_knee", "gated",
              "gated_in_field", "guarded_held", "above_base_only")
reports = []
for line in sys.stdin:
    line = line.strip()
    if line.startswith("{"):
        reports.append(json.loads(line))

usable = [report for report in reports
          if report["reproduces"] and report["proofs"]["curve_unexplained"] == 0
          and report["proofs"]["alignment_mismatched"] == 0
          and len(set(report["teams"])) > 1]
print("episodes read %d  passing both self-proofs %d" % (len(reports), len(usable)))

ours = [seat for report in usable for seat in report["seats"] if seat["team"] == "OnlyFarms"]
if not ours:
    # A census of other people's games has no OnlyFarms seat; both seats are then the sample.
    ours = [seat for report in usable for seat in report["seats"]]
print("seats analysed: %d" % len(ours))


def total(seat, plan, field):
    return sum(plans[plan][field] for plans in seat["items"].values() if plan in plans)


print("\nper season, all items pooled (our own seat only)")
print("%-9s %10s %10s %10s %10s %8s" % ("plan", "median", "mean", "p25", "p75", "over 2000"))
for plan in PLAN_NAMES:
    values = sorted(total(seat, plan, "gain") for seat in ours)
    print("%-9s %10.0f %10.0f %10.0f %10.0f %5d/%d"
          % (plan, statistics.median(values), statistics.mean(values),
             values[int(0.25 * (len(values) - 1))], values[int(0.75 * (len(values) - 1))],
             sum(1 for value in values if value > 2000), len(values)))

print("\nper item and plan: median gain over our own seasons, and median peak extra shed slots")
items = sorted({item for seat in ours for item in seat["items"]})
header = "%-12s" % "item" + "".join("%22s" % plan for plan in PLAN_NAMES)
print(header)
for item in items:
    cells = ""
    for plan in PLAN_NAMES:
        gains = [seat["items"][item][plan]["gain"] for seat in ours if item in seat["items"]]
        slots = [seat["items"][item][plan]["peak_extra_slots"] for seat in ours
                 if item in seat["items"]]
        cells += "%22s" % ("%+.0f / e%.0f" % (statistics.median(gains),
                                              statistics.median(slots))) if gains else "%22s" % "-"
    recorded = [seat["items"][item]["recorded"]["mean_price"] for seat in ours
                if item in seat["items"]]
    print("%-12s%s   recorded mean price %.1f" % (item, cells, statistics.median(recorded)))
