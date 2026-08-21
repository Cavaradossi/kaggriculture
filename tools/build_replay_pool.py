"""Build a compact, auditable opponent pool from downloaded Kaggle replays."""
import argparse
import gzip
import hashlib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import find_episode_file, load_episode  # noqa: E402


DEFAULT_EPISODES = (91537595, 91542164, 91600096, 91603791, 91614855, 91620377)


def _path(replay_dir, episode_id):
    return find_episode_file(replay_dir, episode_id)


def build(replay_dir, episode_ids):
    episodes = []
    for episode_id in episode_ids:
        source = _path(replay_dir, episode_id)
        replay = load_episode(source)
        statuses = list(replay.get("statuses", ()))
        rewards = list(replay.get("rewards", ()))
        if statuses != ["DONE", "DONE"] or len(rewards) != 2:
            raise ValueError(f"episode {episode_id} is not a completed two-player game")
        if min(rewards) < 60000:
            raise ValueError(f"episode {episode_id} does not meet the 60000 quality floor")
        # Replay row 0 is the initialized state. The action returned for
        # observation.step == s is stored on replay row s+1.
        actions = [[seat.get("action") for seat in step]
                   for step in replay.get("steps", ())[1:]]
        canonical = json.dumps(actions, sort_keys=True, separators=(",", ":"))
        episodes.append({
            "episode_id": int(replay["info"]["EpisodeId"]),
            "teams": list(replay["info"].get("TeamNames", ())),
            "rewards": rewards,
            "statuses": statuses,
            "seed": replay["info"].get("seed"),
            "module_version": replay.get("module_version"),
            "action_sha256": hashlib.sha256(canonical.encode()).hexdigest(),
            "actions": actions,
        })
    return {
        "schema_version": 1,
        "source": "Kaggle public episode replays",
        "quality_rule": "DONE/DONE, two known high-ranked teams, both terminal balances >= 60000",
        "limitation": (
            "Actions are open-loop replay fixtures. They preserve observed pressure but do not "
            "reconstruct the original agent's response to a counterfactual board."
        ),
        "episodes": episodes,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay-dir", default="replay")
    parser.add_argument("--output", default="tests/fixtures/frozen_replay_pool.json.gz")
    parser.add_argument("--manifest", default="tests/fixtures/frozen_replay_pool_manifest.json")
    parser.add_argument("episode_ids", nargs="*", type=int, default=DEFAULT_EPISODES)
    args = parser.parse_args()
    pool = build(args.replay_dir, args.episode_ids or DEFAULT_EPISODES)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8") as handle:
                json.dump(pool, handle, sort_keys=True, separators=(",", ":"))
    manifest = dict(pool)
    manifest["episodes"] = [
        {k: v for k, v in episode.items() if k != "actions"}
        for episode in pool["episodes"]
    ]
    with open(args.manifest, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
