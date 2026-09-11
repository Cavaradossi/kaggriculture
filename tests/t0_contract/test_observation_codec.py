from tools.obs_codec import encode_observation, farm_money


def test_encode_observation_keeps_player():
    class _Obs:
        player = 1
        day = 3
        hour = 2
        farms = [{"money": 10}, {"money": 20}]
        private = {"seeds": {}}
        market = {}
        town = {}

        def toDict(self):
            return {
                "day": self.day,
                "hour": self.hour,
                "farms": self.farms,
                "private": self.private,
                "market": self.market,
                "town": self.town,
            }

    encoded = encode_observation(_Obs())
    assert encoded["player"] == 1
    assert encoded["private"]["seeds"] == {}


def test_encode_observation_keeps_step_when_todict_omits_it():
    class _Obs:
        player = 1
        step = 712
        day = 29
        hour = 16
        farms = [{}, {}]
        private = {}
        market = {}
        town = {}

        def toDict(self):
            return {"day": self.day, "hour": self.hour, "farms": self.farms}

    encoded = encode_observation(_Obs())
    assert encoded["step"] == 712
    assert encoded["player"] == 1


def test_farm_money_reads_shared_farms():
    class _Farm(dict):
        pass

    class _State:
        observation = type("O", (), {"farms": [_Farm(money=111.0), _Farm(money=222.0)]})()

    class _Env:
        state = [_State(), _State()]

    assert farm_money(_Env(), 0) == 111.0
    assert farm_money(_Env(), 1) == 222.0
