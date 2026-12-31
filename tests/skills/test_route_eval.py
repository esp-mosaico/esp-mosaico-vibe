"""Exercise the offline evaluator without an agent or model credentials."""
import json
from pathlib import Path
import runpy

import pytest

evaluator = runpy.run_path(str(Path(__file__).with_name("route_eval.py")))
root = evaluator["ROOT"]
score = evaluator["score"]


def answers():
    _, _, cases = evaluator["inputs"](root)
    return [dict(id=i, primary=c["primary"], also=c.get("also", []), boundary="test")
            for i, c in enumerate(cases, 1)]


def test_blind_tasks():
    prompt, _, cases = evaluator["inputs"](root)
    tasks = json.loads(prompt.rsplit("\nRequests:\n", 1)[1])
    assert tasks == [dict(id=i, prompt=c["prompt"]) for i, c in enumerate(cases, 1)]


def test_distinguish_primary_required_and_exact():
    rows = answers()
    count = len(rows)
    assert score(root, json.dumps(rows))["exact"] == count
    rows[0]["also"] = []
    rows[1]["also"].append("mosaico-power")
    rows[2]["primary"] = "mosaico-power"
    result = score(root, json.dumps(rows))
    assert (result["primary"], result["required"], result["exact"]) == (
        count - 1, count - 2, count - 3)
    assert [d["id"] for d in result["differences"]] == [1, 2, 3]


@pytest.mark.parametrize("change", [None, {"id": 2}, {"primary": "unknown"},
                                    {"also": ["gsp-sim", "gsp-sim"]}, {"boundary": ""}])
def test_invalid_model_output(change):
    rows = answers()
    if change is None:
        rows.pop()
    else:
        rows[0].update(change)
    with pytest.raises(ValueError):
        score(root, json.dumps(rows))
