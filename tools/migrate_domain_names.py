"""Reproduce the mechanical baseline naming migration; not an online module.

Frozen submissions and experimental evidence are never rewritten. The emitted
map is retained with migration evidence so historical names remain traceable.
"""
import ast
import io
import json
from pathlib import Path
import re
import tokenize

ROOT = Path(__file__).resolve().parents[1]
LAYER_NAMES = {
    "e6_consumer": "opponent_flow_consumer",
    "option_consumer_q56": "supply_crop_controller",
    "option_consumer_v3": "supply_conditioned_expansion",
    "option_consumer_v2": "reserve_guarded_expansion",
    "option_consumer": "fixed_expansion_targets",
    "herd_feed_oracle": "herd_feed_budget",
    "resource_oracle": "fixed_resource_targets",
    "staged_cap2": "staged_land_expansion",
    "l0_starter": "starter_policy",
}
FILE_NAMES = {
    "evaluate_e6": "evaluate_opponent_flow",
    "evaluate_e5": "evaluate_land_expansion",
    "evaluate_e4": "evaluate_animal_allocation",
    "e5_joint_ab": "land_joint_comparison",
    "_e5_joint_game": "_land_joint_game",
    "_e5_debug": "_land_debug",
    "_e5_quicktest": "_land_quicktest",
    "e0_evaluator_calibration": "evaluator_calibration",
    "q56_signal_validation": "supply_signal_validation",
    "q56_offline_distillation": "supply_controller_distillation",
    "p4_state_controlled_remine": "state_controlled_remine",
    "option_consumer_attribution_q53": "expansion_trace_attribution",
    "option_consumer_attribution_q54": "expansion_opponent_attribution",
    "option_consumer_attribution_q55": "supply_expansion_attribution",
    "test_e6_opp": "test_opponent_flow",
    "test_e5_land": "test_land_expansion",
    "test_l1_caps": "test_runtime_capabilities",
    "test_e3_caps": "test_animal_capabilities",
    "test_e2b_e3_layers": "test_mission_supply_layers",
    "test_e0_obs_codec": "test_observation_codec",
    "test_tools_e1_e2": "test_evaluation_tools",
    "test_q56_signal_layer": "test_supply_signal_layer",
    "stage2_verify": "candidate_confirmation",
    "run_stage2": "run_candidate_confirmation",
}
SYMBOLS = {
    "reset_q56_feature_log": "reset_crop_feature_log",
    "Q56_FEATURE_LOG": "CROP_CONTROLLER_FEATURE_LOG",
    "_V3_PRICE_HIST": "_DAILY_PRICE_HISTORY",
    "_V3_LAST_RECORDED_DAY": "_LAST_PRICE_SAMPLE_DAY",
    "_v3_record_prices": "_record_daily_prices",
    "_v3_price_slope": "_daily_price_change_fraction",
    "_q56_classify_state": "_classify_opponent_supply_state",
    "_q56_arm_caps": "_crop_action_caps",
    "_q56_feature_key": "_supply_feature_key",
    "STAGE_L3_DENY": "STAGE_MARKET_DENIAL",
    "STAGE_CACHED_L1": "STAGE_PLAN_REBUILD",
}
KING_PREFIXES = {
    "_V3J2_S1": "_OPENING_SHOP", "_DUSTA_V2": "_TERMINAL_SPARE_SLOT",
    "_DUSTA": "_TERMINAL", "_SUPER": "_OPENING_RESPONSE",
    "_V2": "_RECOVERY", "_CHAMP": "_RECOVERY_WRAPPER",
    "_SFM": "_SHOP_MARKET", "_AEGISFARM_V1": "_STRUCTURAL_WRAPPER",
    "_OQ": "_OPENING_QUANTITY", "_AR": "_ROUTER_MIRROR",
    "_Q30V1": "_VIRTUAL_CASH", "_Q30": "_WHEAT_PROBE",
    "_V3_ORIG": "_ANIMAL_PICKUP_ORIGINAL", "_V3M": "_MARKET_TAIL",
    "_V4B": "_NEXT_DAY_CASH", "_V4E": "_SECOND_YARN",
    "_RC3": "_MARGINAL_CAPITAL", "_RC4": "_LATE_HIRE",
}
KING_NAMES = {
    "_cat": "_shop_category", "_s2": "_second_shop_category",
    "_fam": "_shop_family", "_key": "_phase_key",
    "_feat": "_market_features", "_dist": "_market_feature_distance",
    "_market": "_nearest_market_orders", "_safe": "_sanitize_structure",
    "SHOPN": "SHOP_NAMES", "_TS": "_MARKET_FEATURE_SCALES",
    "BAL": "BALANCED_SHOPS", "MILK": "MILK_SHOPS",
    "dusta_kaggle_entry": "terminal_return_entry",
    "dusta_v2_kaggle_entry": "terminal_spare_slot_entry",
    "_dusta_terminal_v2": "_terminal_spare_slot_action",
    "_dusta_terminal_overlay": "_terminal_return_action",
    "dusta_super_kaggle_entry": "opening_response_entry",
    "replay_distilled_super_agent_v2": "structural_recovery_entry",
    "aegisfarm_v1": "structural_wrapper_entry",
    "opening_q_agent": "opening_quantity_entry",
    "capital_adaptive_aegis": "capital_response_entry",
    "anti_router_syncmirror": "router_mirror_entry",
    "generic_q30": "wheat_probe_entry",
    "generic_q30_v1": "virtual_cash_entry",
    "q30_v2a": "supply_sale_entry",
    "q30_v3": "production_distance_entry",
    "q30_v3t": "sale_cooldown_entry",
    "q30_v3h": "herd_sale_entry",
    "q30_v3m": "market_tail_entry",
    "q30_v4b": "next_day_reserve_entry",
    "q30_v4e": "second_yarn_reserve_entry",
    "king_v4e_rc3": "marginal_capital_entry",
    "king_v4e_rc4": "late_hire_entry",
    "_q30v2a_base": "_supply_sale_base",
    "_q30v1_cap_wheat": "_cap_wheat_by_virtual_cash",
}


def replace_words(text, names):
    pattern = r"(?<![A-Za-z0-9_])(" + "|".join(
        re.escape(k) for k in sorted(names, key=len, reverse=True)) + r")(?![A-Za-z0-9_])"
    return re.sub(pattern, lambda match: names[match.group()], text)


def king_names(source):
    names = dict(KING_NAMES)
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type != tokenize.NAME:
            continue
        for old, new in KING_PREFIXES.items():
            if tok.string.startswith(old + "_"):
                names.setdefault(tok.string, new + tok.string[len(old):])
            if tok.string.startswith(old.lower() + "_"):
                names.setdefault(tok.string, new.lower() + tok.string[len(old):])
    return names


def rewrite_python(source, names, *, king=False):
    tokens = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        value = tok.string
        if tok.type == tokenize.NAME:
            value = names.get(value, value)
        elif tok.type in (tokenize.COMMENT, tokenize.STRING) and not king:
            # Dotted imports and executable code in test child strings also migrate.
            # Evidence filenames in strings retain their historical basenames.
            if not ("experiments/" in value or "prereg" in value or "results" in value):
                value = replace_words(value, names)
        elif tok.type == tokenize.COMMENT and king:
            # Original narrative remains available in the frozen submission.
            value = ""
        tokens.append(tok._replace(string=value))
    result = tokenize.untokenize(tokens)
    ast.parse(result)
    return result


def main():
    marker = ROOT / "src/agent/experiments/results/baseline_cleanup/name_map.json"
    if marker.exists():
        raise SystemExit("migration already applied; inspect name_map.json")
    sources = [p for folder in ("src/agent", "tools", "tests")
               for p in (ROOT / folder).rglob("*.py")
               if "experiments" not in p.parts and "submissions" not in p.parts
               and p.name != Path(__file__).name]
    names = dict(SYMBOLS)
    names.update(FILE_NAMES)
    names.update(LAYER_NAMES)
    for path in sources:
        source = path.read_text(encoding="utf-8-sig")
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type != tokenize.NAME:
                continue
            value = tok.string
            for old, new in sorted(LAYER_NAMES.items(), key=lambda pair: len(pair[0]), reverse=True):
                if old in value:
                    value = value.replace(old, new)
                if old.upper() in value:
                    value = value.replace(old.upper(), new.upper())
            if value != tok.string:
                names[tok.string] = value
    renamed_files = {}
    for path in sources:
        source = path.read_text(encoding="utf-8-sig")
        updated = rewrite_python(source, names)
        new_stem = names.get(path.stem, path.stem)
        if path.stem.startswith("test_"):
            new_stem = names.get(path.stem, "test_" + names.get(path.stem[5:], path.stem[5:]))
        destination = path.with_name(new_stem + path.suffix)
        if destination != path:
            if destination.exists():
                raise ValueError(f"rename collision: {destination}")
            renamed_files[str(path.relative_to(ROOT))] = str(destination.relative_to(ROOT))
            path.rename(destination)
        if updated != source:
            destination.write_text(updated, encoding="utf-8", newline="\n")
    strategy_path = ROOT / "src/agent/params/strategy.json"
    data = json.loads(strategy_path.read_text())
    for section in ("layers", "params"):
        data[section] = {LAYER_NAMES.get(k, k): v for k, v in data[section].items()}
    data["_note"] = "Legacy Hungarian configuration only. Root main.py is the King production policy. Archived layers remain disabled."
    strategy_path.write_text(json.dumps(data, indent=2) + "\n")
    legacy = ROOT / "legacy_main.py"
    legacy.write_bytes((ROOT / "main.py").read_bytes())
    frozen = (ROOT / "tests/fixtures/submissions/king/main.py").read_text()
    king_mapping = king_names(frozen)
    production = rewrite_python(frozen, king_mapping, king=True)
    production = ('"""King public-state policy; frozen submission 56079669 is the regression control.\n'
                  'Shop-conditioned action sequences plus nearest-state market orders.\n'
                  'Ordered function captures are intentional; final agent must remain last.\n'
                  'Compressed data and embedded source retain their frozen byte identity.\n"""\n'
                  + production.lstrip())
    (ROOT / "main.py").write_text(production, encoding="utf-8", newline="\n")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps({"legacy_symbols": names, "files": renamed_files,
                                  "king_symbols": king_mapping}, indent=2) + "\n")


if __name__ == "__main__":
    main()
