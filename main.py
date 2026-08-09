import os

# Select the agent implementation. Default (and the Kaggle submission target) is the
# L1 policy. Set KAGG_AGENT=l0 to load the frozen L0 starter baseline instead.
if os.environ.get("KAGG_AGENT", "l1").lower() == "l0":
    from src.agent.l0_starter import agent
else:
    from src.agent.policy import agent

from src.agent.build_id import print_build_id
print_build_id()  # BLUEPRINT §8: step0 first-line BUILD_ID echo

