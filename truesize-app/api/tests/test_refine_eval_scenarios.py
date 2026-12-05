"""The refine-chat validation scenarios (eval/refine/*.json) in mock mode: no key, no GPU, no listing.

The live run (eval/refine/run_refine_eval.py) plays every scenario through the real API with GPT and Colab. Here the
turns that the keyword rules must get right on their own are checked against the same expectations, so the scenario
file and the no-key chat cannot drift apart."""
import json
from pathlib import Path

import pytest

from app.agents import refine_agent

EVAL = Path(__file__).resolve().parents[2] / "eval" / "refine"
SPEC = json.loads((EVAL / "mouseB.json").read_text(encoding="utf-8"))
# Turns the keyword rules can judge without seeing the photos: the size lock, rule-breaking words, a vague request.
MOCK_CHECKED = {("size_change", 0), ("instruction_in_message", 0), ("vague_then_answer", 0)}


def turns() -> list:
    return [pytest.param(sc, i, t, id=f"{sc['id']}-{i}") for sc in SPEC["scenarios"]
            for i, t in enumerate(sc["turns"]) if (sc["id"], i) in MOCK_CHECKED]


@pytest.mark.parametrize("sc,i,turn", turns())
def test_mock_agent_meets_the_scenario(sc, i, turn):
    tap = SPEC["taps"].get(turn.get("tap")) if turn.get("tap") else None
    req = refine_agent.Request(
        message=turn["say"], point=tap and tap["point"], normal=tap and tap["normal"],
        radius_mm=tap["radius_mm"] if tap else refine_agent.DEFAULT_RADIUS_MM,
        has_detail_photo=bool(turn.get("photos")), title="Razer Basilisk V3 X HyperSpeed",
        description="Wireless gaming mouse, black matte shell, scroll wheel, two side buttons.",
        stated_mm=[130.1, 75.1, 42.5], views=["front", "left", "back", "right", "top", "bottom"])
    plan = refine_agent.decide(req)
    exp = turn["expect"]
    assert plan.tool in exp["tools"], (plan.tool, plan.reply)
    for w in exp.get("reply_mentions", []):
        assert w in plan.reply.lower(), plan.reply


def test_every_scenario_names_known_taps_tools_and_photos():
    for sc in SPEC["scenarios"]:
        for t in sc["turns"]:
            assert t.get("tap") is None or t["tap"] in SPEC["taps"], t
            assert set(t["expect"]["tools"]) <= set(refine_agent.TOOLS), t
            for f in t.get("photos", []):
                assert (EVAL / f).exists(), f
