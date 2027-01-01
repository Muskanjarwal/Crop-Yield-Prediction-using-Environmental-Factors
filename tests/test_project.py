import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import model  # noqa: E402

DATA = json.loads((ROOT / "site" / "data.json").read_text())


def test_model_beats_guessing_common_crops_on_hidden_states():
    climate, share, grown, _ = model.load()
    states = climate.index.get_level_values(0).to_numpy()
    scores, common = model.predict_hidden_states(
        climate.drop(columns=["lat", "lon"]).to_numpy(), grown.to_numpy(), states)
    main_crop = share[grown.columns].to_numpy().argmax(axis=1)
    ours = model.measure(scores, grown.to_numpy(), main_crop)
    guess = model.measure(common, grown.to_numpy(), main_crop)
    assert ours["top3_grown"] > guess["top3_grown"] + 0.08
    assert abs(ours["top3_grown"] - DATA["metrics"]["model"]["top3_grown"]) < 0.02


def test_similar_districts_are_always_in_another_state():
    states = np.array(["A"] * 20 + ["B"] * 20)
    features = np.random.default_rng(0).normal(size=(40, 3))
    similar = model.similar_districts(features, states)
    assert (states[similar] != states[:, None]).all()


def test_dry_districts_are_not_told_to_plant_rice():
    rice = DATA["crops"].index("Rice")
    for d in DATA["districts"]:
        if d["rain"] < model.THIRSTY_RAIN:
            assert rice not in [crop for crop, *_ in d["ideas"]]
        else:
            assert not d["tooThirsty"]


def test_website_data_is_consistent():
    districts = DATA["districts"]
    assert len(districts) == DATA["metrics"]["districts"]
    for d in districts:
        assert d["crops"] and 6 < d["lat"] < 38 and 68 < d["lon"] < 98
        local = {crop for crop, *_ in d["crops"]}
        for crop, count, examples, _ in d["ideas"]:
            assert crop not in local and model.MIN_GROWERS <= count <= DATA["similar"]
            assert all(districts[e]["state"] != d["state"] for e in examples)
