"""Frozen tools table and packaged table must share bytes."""
import hashlib
from pathlib import Path

from src.agent.overlay_lookup import TABLE_PATH, bucket_key, lookup_option, load_table
from tools.overlay_distill import lookup_option as tools_lookup


def test_packaged_table_matches_tools_bytes():
    tools = Path("tools/overlay_distill_table.json").read_bytes()
    packaged = Path(TABLE_PATH).read_bytes()
    assert hashlib.sha256(tools).hexdigest() == hashlib.sha256(packaged).hexdigest()


def test_lookup_matches_tools_on_known_bucket():
    feat = {"day": 8, "paid_land": 0, "cash_bucket": 0, "sellable_bucket": 0}
    table = load_table()["table"]
    from tools.overlay_distill_agent import _load_table, TABLE_PATH as TP
    tools_table = _load_table(TP)["table"]
    assert lookup_option(table, feat)["id"] == tools_lookup(tools_table, feat)["id"]
    assert bucket_key(feat) == "8|0|0|0"
