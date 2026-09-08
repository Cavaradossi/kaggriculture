"""Evaluate the current agent against every seat of the frozen replay pool."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.policy import agent  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tests.fixtures.replay_opponents import load_pool, replay_agent  # noqa: E402


def main():
    set_run_mode(RunMode.LOCAL_DEV)
    print("episode,source_seat,play_seat,seed,reward,status,opponent_reward")
    for episode in load_pool()["episodes"]:
        for source_seat in (0, 1):
            for play_seat in (0, 1):
                reset_sessions()
                opponent = replay_agent(episode["episode_id"], source_seat)
                agents = [agent, opponent] if play_seat == 0 else [opponent, agent]
                env = make("kaggriculture", configuration={"seed": episode["seed"]})
                env.run(agents)
                own, other = play_seat, 1 - play_seat
                print(f"{episode['episode_id']},{source_seat},{play_seat},{episode['seed']},"
                      f"{env.state[own].reward},{env.state[own].status},"
                      f"{env.state[other].reward}")


if __name__ == "__main__":
    main()
