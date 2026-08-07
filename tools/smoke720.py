import time
from kaggle_environments import make

t0 = time.perf_counter()
env = make("kaggriculture")
env.run(["pass", "pass"])
elapsed = time.perf_counter() - t0

status_list = [s.status for s in env.state]
reward_list = [s.reward for s in env.state]
num_steps = len(env.steps)

print("steps :", num_steps, "(expect 720: env.run overwrites the single initial step)")
print("status:", status_list, "(expect ['DONE', 'DONE'])")
print("reward:", reward_list, "(expect [3000, 3000])")
print("t_episode = %.3fs" % elapsed)
assert num_steps == 720 and status_list == ["DONE", "DONE"] and reward_list == [3000.0, 3000.0]
print("SMOKE720 OK")