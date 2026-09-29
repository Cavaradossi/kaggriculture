"""Spawn-isolated file-path agent. Does not import root main.py."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import multiprocessing as mp
import os
import sys
import traceback
from copy import deepcopy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Must be set before any child interpreter starts (string-hash determinism):
# setting it here, in the parent, makes every ``spawn`` child inherit a fixed
# hash seed. The worker sets thread-count env vars only, which is too late for
# PYTHONHASHSEED (the interpreter reads it at its own startup).
os.environ.setdefault("PYTHONHASHSEED", "0")


def _isolated_agent_worker(path, connection, reload_on_reset=False, entry_rule="name"):
    try:
        for key, value in (
            ("OPENBLAS_NUM_THREADS", "1"),
            ("OMP_NUM_THREADS", "1"),
            ("MKL_NUM_THREADS", "1"),
            ("NUMEXPR_NUM_THREADS", "1"),
        ):
            os.environ.setdefault(key, value)
        root = os.path.dirname(os.path.abspath(path))

        def load_target():
            os.chdir(root)
            for name in list(sys.modules):
                if name == "main" or name == "src" or name.startswith("src."):
                    del sys.modules[name]
            sys.path[:] = [
                entry for entry in sys.path
                if os.path.abspath(entry or os.curdir) != ROOT
            ]
            if root not in sys.path:
                sys.path.insert(0, root)
            module_name = "__isolated_agent_%s__" % hashlib.sha256(
                os.path.abspath(path).encode("utf-8")
            ).hexdigest()[:16]
            sys.modules.pop(module_name, None)
            spec = importlib.util.spec_from_file_location(module_name, path)
            if spec is None or spec.loader is None:
                raise RuntimeError("cannot load module from %s" % path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            try:
                spec.loader.exec_module(module)
            except BaseException:
                sys.modules.pop(module_name, None)
                raise
            loaded = vars(module)
            if entry_rule == "positional":
                # What kaggle_environments actually does: bind the LAST callable in the module
                # namespace whatever it is called, then truncate the arguments to its co_argcount.
                # `tools/package.py` selects the same way, so the release identity (fingerprint_v1)
                # is computed over the callable that will really run online. The name rule below is
                # kept as the default because the ladder cache rows were measured under it, and
                # mixing the two in one comparison is exactly the defect MODELING 8.5 records.
                callables = [value for value in loaded.values() if callable(value)]
                if not callables:
                    raise RuntimeError("no callable found in %s" % path)
                target = callables[-1]
            elif "agent" in loaded and callable(loaded["agent"]):
                target = loaded["agent"]
            elif "king_v4e_rc4" in loaded and callable(loaded["king_v4e_rc4"]):
                target = loaded["king_v4e_rc4"]
            else:
                callables = [value for value in loaded.values() if callable(value)]
                if not callables:
                    raise RuntimeError("no callable found in %s" % path)
                target = callables[-1]
            return loaded, target

        namespace, agent = load_target()

        def reset_target_state():
            hook = namespace.get("reset_sessions")
            if callable(hook):
                hook()

        connection.send(("ready", getattr(agent, "__name__", "<unknown>")))
        while True:
            message = connection.recv()
            if message is None:
                break
            if message == ("reset",):
                if reload_on_reset:
                    namespace, agent = load_target()
                else:
                    reset_target_state()
                connection.send(("reset", None))
                continue
            if message == ("telemetry",):
                payload = getattr(agent, "telemetry", {})
                connection.send(("telemetry", deepcopy(payload)))
                continue
            observation, configuration = message
            try:
                result = agent(observation, configuration)
            except TypeError:
                result = agent(observation)
            connection.send(("action", result))
    except BaseException:
        connection.send(("error", traceback.format_exc()))
    finally:
        connection.close()


class IsolatedFileAgent:
    """Callable proxy whose imports cannot leak across competing worktrees."""

    def __init__(self, path, startup_timeout=60.0, action_timeout=30.0,
                 reset_timeout=10.0, reload_on_reset=True, entry_rule="name"):
        if entry_rule not in ("name", "positional"):
            raise ValueError("entry_rule must be 'name' or 'positional'")
        context = mp.get_context("spawn")
        parent, child = context.Pipe()
        self._connection = parent
        self._process = context.Process(
            target=_isolated_agent_worker,
            args=(os.path.abspath(path), child, bool(reload_on_reset), entry_rule),
            daemon=False,
        )
        self._process.start()
        self._action_timeout = action_timeout
        self._reset_timeout = reset_timeout
        if not self._connection.poll(startup_timeout):
            self.close()
            raise TimeoutError("isolated agent startup timed out: %s" % path)
        kind, payload = self._connection.recv()
        if kind != "ready":
            self.close()
            raise RuntimeError(payload)
        # Which module-level name the loader actually bound, so a release record can state that a
        # fingerprint was taken from `ig_agent` rather than from a same-file `agent` that Kaggle
        # would never call.
        self.entry_name = payload

    def __call__(self, observation, configuration):
        from tools.obs_codec import encode_observation
        try:
            self._connection.send((encode_observation(observation, configuration),
                                   configuration))
        except (BrokenPipeError, EOFError, OSError) as exc:
            raise RuntimeError("isolated agent pipe failed") from exc
        if not self._connection.poll(self._action_timeout):
            self.close()
            raise TimeoutError("isolated agent action timed out")
        try:
            kind, payload = self._connection.recv()
        except (BrokenPipeError, EOFError, OSError) as exc:
            raise RuntimeError("isolated agent pipe closed") from exc
        if kind == "error":
            raise RuntimeError(payload)
        return payload

    def reset(self):
        try:
            self._connection.send(("reset",))
        except (BrokenPipeError, EOFError, OSError) as exc:
            raise RuntimeError("isolated agent reset pipe failed") from exc
        if not self._connection.poll(self._reset_timeout):
            self.close()
            raise TimeoutError("isolated agent reset timed out")
        kind, payload = self._connection.recv()
        if kind == "error":
            raise RuntimeError(payload)
        if kind != "reset":
            raise RuntimeError("unexpected isolated agent response %r" % kind)

    def telemetry(self):
        """Return a copy of optional agent telemetry from the isolated worker."""
        try:
            self._connection.send(("telemetry",))
        except (BrokenPipeError, EOFError, OSError) as exc:
            raise RuntimeError("isolated agent telemetry pipe failed") from exc
        if not self._connection.poll(self._reset_timeout):
            self.close()
            raise TimeoutError("isolated agent telemetry timed out")
        kind, payload = self._connection.recv()
        if kind == "error":
            raise RuntimeError(payload)
        if kind != "telemetry":
            raise RuntimeError("unexpected isolated agent response %r" % kind)
        return payload

    def close(self):
        if getattr(self, "_connection", None) is not None:
            try:
                self._connection.send(None)
            except (BrokenPipeError, EOFError, OSError):
                pass
            self._connection.close()
            self._connection = None
        if getattr(self, "_process", None) is not None:
            self._process.join(timeout=2)
            if self._process.is_alive():
                self._process.terminate()
                self._process.join(timeout=2)
            self._process = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class ObservedAgent:
    def __init__(self, inner):
        self.inner = inner
        self.actions = []
        self.failure = None

    def __call__(self, observation, configuration):
        try:
            action = self.inner(observation, configuration)
        except BaseException as exc:
            self.failure = repr(exc)
            action = {"farmer": ["PASS"], "hands": [], "market": []}
        self.actions.append(deepcopy(action))
        return action


def action_digest(actions):
    blob = json.dumps(actions, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()
    return hashlib.sha256(blob).hexdigest()


def fingerprint_vs_pass(path, seed=0, startup_timeout=90.0, action_timeout=120.0):
    """Run IsolatedFileAgent vs PASS at ``seed``. Does not import root main.py."""
    from kaggle_environments import make

    with IsolatedFileAgent(path, startup_timeout=startup_timeout,
                           action_timeout=action_timeout) as agent:
        observed = ObservedAgent(agent)
        env = make("kaggriculture", configuration={"seed": seed})
        env.run([observed, "pass"])
    failure = observed.failure
    status = "CRASH" if failure else env.state[0].status
    return {
        "seed": seed,
        "status": status,
        "error": failure,
        "digest": action_digest(observed.actions) if not failure else None,
        "steps": len(env.steps),
        "reward": float(env.state[0].reward or 0.0),
    }
