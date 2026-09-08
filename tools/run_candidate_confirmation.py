"""Cross-platform Stage-2 verification driver.

This replaces the repository-root shell wrapper for Windows/macOS parity while
keeping all evaluation semantics in :mod:`tools.candidate_confirmation`.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import candidate_confirmation


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", choices=("pool", "live", "file"), default="pool")
    parser.add_argument("file_opponent", nargs="?")
    parser.add_argument("--top-k", type=int, default=8)
    parser.add_argument("--search-json", default="replay_catalog/references/param_search.json")
    args = parser.parse_args(argv)
    if not os.path.isfile(args.search_json):
        parser.error("%s missing; run param_search.py first" % args.search_json)
    forwarded = ["--search-json", args.search_json, "--top-k", str(args.top_k),
                 "--mode", args.mode]
    if args.mode == "file":
        if not args.file_opponent:
            parser.error("file mode requires an opponent path")
        forwarded += ["--file-opponent", args.file_opponent]
    return candidate_confirmation.main(forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
