"""Record episode-level outcomes for selected Kaggle submissions.

This tool reads Kaggle's episode listing only. It does not download raw replays.
Use raw replay sync only after this snapshot identifies a loss or draw worth
action-level inspection.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_operator_identity(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "team_id" not in payload:
        raise ValueError(f"operator identity missing team_id: {path}")
    return payload


def get_field(value: Any, *names: str) -> Any:
    for name in names:
        if isinstance(value, dict) and name in value:
            return value[name]
        if hasattr(value, name):
            return getattr(value, name)
    return None


def serializable(value: Any) -> Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [serializable(item) for item in value]
    if isinstance(value, tuple):
        return [serializable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): serializable(item) for key, item in value.items()}
    if hasattr(value, "__dict__"):
        return {
            str(key): serializable(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }
    return str(value)


def parse_time(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()
    text = str(value)
    if not text:
        return None
    return text


def agent_rows(episode: Any) -> list[dict[str, Any]]:
    agents = get_field(episode, "agents", "agent")
    if agents is None:
        return []
    return list(agents)


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    public_rows = [row for row in rows if row.get("episode_type") == "public"]
    losses = [row for row in public_rows if row["outcome"] == "L"]
    draws = [row for row in public_rows if row["outcome"] == "D"]
    wins = [row for row in public_rows if row["outcome"] == "W"]
    margins = [row["margin"] for row in public_rows if isinstance(row.get("margin"), (int, float))]
    first_half = []
    second_half = []
    if public_rows:
        ordered = sorted(public_rows, key=lambda row: row.get("create_time") or "")
        midpoint = len(ordered) // 2
        first_half = ordered[:midpoint]
        second_half = ordered[midpoint:]
    return {
        "public_games": len(public_rows),
        "validation_games": sum(1 for row in rows if row.get("episode_type") == "validation"),
        "wins": len(wins),
        "draws": len(draws),
        "losses": len(losses),
        "win_rate": (len(wins) + 0.5 * len(draws)) / len(public_rows) if public_rows else None,
        "mean_margin": statistics.fmean(margins) if margins else None,
        "median_margin": statistics.median(margins) if margins else None,
        "first_half": outcome_counts(first_half),
        "second_half": outcome_counts(second_half),
        "loss_episode_ids": [row["episode_id"] for row in losses],
    }


def outcome_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "games": len(rows),
        "wins": sum(1 for row in rows if row["outcome"] == "W"),
        "draws": sum(1 for row in rows if row["outcome"] == "D"),
        "losses": sum(1 for row in rows if row["outcome"] == "L"),
    }


def classify_episode(episode: Any, team_id: int) -> dict[str, Any]:
    episode_id = get_field(episode, "episode_id", "id", "EpisodeId")
    create_time = parse_time(get_field(episode, "create_time", "createTime"))
    raw_episode_type = str(
        get_field(episode, "episode_type", "episodeType", "type") or ""
    ).lower()
    if "validation" in raw_episode_type:
        episode_type = "validation"
    elif "public" in raw_episode_type:
        episode_type = "public"
    elif raw_episode_type:
        episode_type = raw_episode_type
    else:
        episode_type = "unknown"
    agents = agent_rows(episode)
    own = []
    opponents = []
    for agent in agents:
        agent_team = get_field(agent, "team_id", "teamId", "TeamId")
        try:
            agent_team_id = int(agent_team)
        except (TypeError, ValueError):
            agent_team_id = None
        if agent_team_id == team_id:
            own.append(agent)
        else:
            opponents.append(agent)
    own_reward = get_field(own[0], "reward", "Reward") if own else None
    opp_reward = get_field(opponents[0], "reward", "Reward") if opponents else None
    try:
        own_value = float(own_reward)
        opp_value = float(opp_reward)
        margin = own_value - opp_value
    except (TypeError, ValueError):
        own_value = None
        opp_value = None
        margin = None
    if margin is None:
        outcome = "UNKNOWN"
    elif margin > 0:
        outcome = "W"
    elif margin < 0:
        outcome = "L"
    else:
        outcome = "D"
    if len(own) == 2:
        episode_type = "validation"
    elif episode_type in {"", "unknown"}:
        episode_type = "public"
    return {
        "episode_id": episode_id,
        "create_time": create_time,
        "episode_type": episode_type,
        "outcome": outcome,
        "own_reward": own_value,
        "opponent_reward": opp_value,
        "margin": margin,
        "own_team_name": get_field(own[0], "team_name", "teamName", "TeamName") if own else None,
        "opponent_team_id": get_field(opponents[0], "team_id", "teamId", "TeamId") if opponents else None,
        "opponent_team_name": get_field(opponents[0], "team_name", "teamName", "TeamName") if opponents else None,
    }


def fetch_episodes(submission_ids: list[str], team_id: int) -> dict[str, Any]:
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    result: dict[str, Any] = {}
    for submission_id in submission_ids:
        episodes = api.competition_list_episodes(submission_id=int(submission_id))
        rows = [classify_episode(episode, team_id) for episode in episodes]
        result[submission_id] = {
            "rows": sorted(rows, key=lambda row: row.get("create_time") or ""),
            "summary": summarize(rows),
        }
    return result


def shown(path: Path) -> str:
    """A repo-relative path when there is one, otherwise the absolute path.

    `relative_to` raises for any path outside the checkout, and `--out` is routinely pointed at a
    scratch directory, so reporting had to stop assuming the file landed inside the repository.
    """
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def recorded_command(argv: list[str]) -> str:
    """The command exactly as it was run, so a citation can be replayed (AGENTS.md rule 1).

    The `source` field used to be rebuilt from the submission ids alone, which silently dropped
    `--identity` and `--out`: a reader replaying the citation could not tell which identity file or
    which output the numbers came from.
    """
    return " ".join(["python", shown(Path(argv[0]).resolve())] + argv[1:])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission-id", action="append", required=True)
    parser.add_argument(
        "--identity",
        type=Path,
        default=ROOT / "replay_catalog" / "references" / "operator-identity.json",
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    identity_path = args.identity if args.identity.is_absolute() else ROOT / args.identity
    out = args.out if args.out.is_absolute() else ROOT / args.out
    identity = read_operator_identity(identity_path)
    team_id = int(identity["team_id"])
    captured_at = utc_now()
    submissions = fetch_episodes(args.submission_id, team_id)
    document = {
        "schema_version": 1,
        "kind": "submission_episode_snapshot",
        "captured_at": captured_at,
        "source": recorded_command(sys.argv),
        "team_id": team_id,
        "team_name": identity.get("team_name"),
        "note": "Episode listing only; raw replay bytes are not downloaded. Public score remains dynamic while the submission is active.",
        "submissions": submissions,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"out": shown(out), "captured_at": captured_at}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
