"""The v9/3 consumption repair changes only the intended engine-known term."""
import ast
import pytest

from tools.town_demand_model import DEFAULT_PARENT, build_source, microcheck


def test_off_bytes_and_input_drift():
    raw = DEFAULT_PARENT.read_bytes()
    assert build_source(raw, False) == raw
    with pytest.raises(ValueError, match='hash mismatch'):
        build_source(raw + b'\n')


def test_every_shop_cadence_history_and_actual_output(tmp_path):
    report = microcheck(out_path=tmp_path / 'microcheck.json')
    assert report['verdict'] == 'PASS'
    assert len(report['cases']) == 96
    assert report['previous_shop_snapshot_inferred_milk'] == 6
    assert report['snapshot_copied']
    assert report['midnight_window_unchanged']
    assert report['official_entry'] == 'ig_agent'


def test_other_layers_and_model_parameters_are_frozen():
    raw = DEFAULT_PARENT.read_bytes()
    built = build_source(raw)
    left, right = ast.parse(raw), ast.parse(built)
    allowed = {'_mpx_draw_units', '_mpx_apply'}
    def outside(tree):
        return [ast.dump(node, include_attributes=False) for node in tree.body
                if not isinstance(node, ast.FunctionDef) or node.name not in allowed]
    assert outside(left) == outside(right)
    body = next(node for node in right.body if isinstance(node, ast.FunctionDef)
                and node.name == '_mpx_apply')
    planned = [node for node in ast.walk(body) if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'planned' for t in node.targets)]
    assert len(planned) == 1 and planned[0].value.value == 6
