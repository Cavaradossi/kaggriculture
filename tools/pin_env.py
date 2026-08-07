import os
import hashlib
import json

import kaggle_environments as ke

ENGINE_PATH = os.path.join(
    os.path.dirname(ke.__file__), "envs", "kaggriculture", "kaggriculture.py")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    info = {
        "kaggle_environments_version": ke.__version__,
        "engine_path": ENGINE_PATH,
        "kaggriculture_py_sha256": sha256(ENGINE_PATH) if os.path.exists(ENGINE_PATH) else None,
    }
    print(json.dumps(info, indent=2))
    with open("tools/pin_env.json", "w") as fh:
        fh.write(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
