"""Future day-level policy module. Not imported by src.agent.policy.

Gating: only wire this into planner_day.decide after
src/agent/experiments/results/championship/phase2_oracle.json has
oracle_gap=true and verdict=STRICTLY_BETTER.

Until then this file documents the intended split:

- planner_day.decide -> schema-valid fallback / existing staged_cap2 timetable
- day compiler (offline teacher) -> option winner
- online consumer -> lookup/tree distilled in CHAMP-P3
"""

SPLIT_AUTHORIZED = False
REASON = "CHAMP-P2 has not recorded an oracle gap"


def day_commit(_snapshot):
    return {"option": "fallback_production", "authorized": SPLIT_AUTHORIZED, "reason": REASON}
