from src.agent.ledger.core import price_for, check_shed_inequality

def test_wheat_anchor():
    assert price_for("WHEAT", 10000 - 400) == 45   # LED-001 anchor P(I0-400)=45
    assert price_for("WHEAT", 10000) == 25
    assert isinstance(price_for("CARROT", 10000), int)

def test_shed_inequality():
    assert check_shed_inequality(80, 5, 0, 10)     # 85 <= 90
    assert check_shed_inequality(89, 1, 0, 10)     # exact buffer boundary
    assert not check_shed_inequality(95, 5, 0, 10) # 100 > 90
    assert not check_shed_inequality(90, 1, 0, 10) # boundary + 1
