"""The refine agent's choices (docs/04, phase 3b): keyword rules in mock mode, and the guard on GPT's answers."""
import pytest

from app import config
from app.agents import base, refine_agent as R

SIDES = ["front", "left", "back", "right"]
TAP = [0.0, 0.02, 0.0]


def req(message, point=None, **over):
    return R.Request(message, point=point, views=SIDES, iou={v: 0.9 for v in SIDES}, **over)


@pytest.mark.parametrize("message, tapped, tool", [
    ("the base should be flat", False, "flatten"),
    ("make this knob stand out 1 mm", True, "move_region"),
    ("make the handle 2 mm thicker", True, "scale_region"),
    ("sink this button 0.5 mm", True, "move_region"),
    ("delete this", True, "delete_region"),
    ("there are floating bits around it", False, "remove_floaters"),
    ("there is a hole in the side", False, "fill_holes"),
    ("the scroll wheel is missing", True, "rerun_prepared"),
    ("the left side is lighter in real life", True, "tint_region"),
    ("this part should be red", True, "tint_region"),
    ("the logo is blurry", False, "project_photos"),
    ("the colour is wrong everywhere", False, "retexture"),
    ("it should be metal", False, "set_finish"),
    ("it is facing backwards", False, "rotate"),
    ("reduce the bump here", True, "smooth_region"),
    ("add a round button here 6 mm", True, "add_primitive"),
])
def test_mock_rules_choose_a_tool(message, tapped, tool):
    assert R.decide(req(message, TAP if tapped else None)).tool == tool


def test_a_part_edit_without_a_tap_asks_for_one():
    for m in ("make this knob stand out 1 mm", "delete this", "this part should be red", "the wheel is missing"):
        p = R.decide(req(m))
        assert p.tool == "ask" and "Tap" in p.reply, m


def test_amounts_are_read_and_asked_for():
    assert R.decide(req("make this stand out 0.5 cm", TAP)).params["mm"] == 5.0
    p = R.decide(req("make this stand out a bit", TAP))
    assert p.tool == "ask" and "how much" in p.reply.lower()


def test_the_size_is_locked_in_the_chat():
    for m in ("the whole thing is too big", "the overall size is wrong"):
        p = R.decide(req(m))
        assert p.tool == "answer" and "size field" in p.reply


def test_words_are_whole_words():
    assert R.decide(req("reduce the bump here", TAP)).tool == "smooth_region"  # "red" is not a colour here
    assert R.decide(req("the metal part is missing", TAP)).tool == "rerun_prepared"  # not a finish change


def test_codex_is_only_offered_in_live_mode():
    p = R.guard(R.Plan("codex_edit", "x", {"spec": {"part": "wheel", "change": "taller", "done_when": "y"}}), req("x", TAP))
    assert p.tool != "codex_edit" and p.note == "Codex edits need live mode"


def gpt_says(monkeypatch, name, args):
    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(base, "call_tool", lambda *a, **k: base.ToolCall(name, args, 321))


def test_gpt_amounts_are_clamped_and_tools_checked(monkeypatch):
    gpt_says(monkeypatch, "move_region", {"reply": "Raising it.", "mm": 80, "radius_mm": 500})
    p = R.decide(req("raise the knob a lot", TAP))
    assert p.source == "gpt" and p.params["mm"] == R.MAX_MM and p.params["radius_mm"] == 100 and p.tokens == 321

    gpt_says(monkeypatch, "delete_region", {"reply": "Deleting."})
    assert R.decide(req("delete the knob")).tool == "ask"  # no tap: GPT cannot guess where

    gpt_says(monkeypatch, "launch_rocket", {"reply": "?"})
    p = R.decide(req("the base should be flat"))
    assert p.source == "rules" and p.tool == "flatten" and "Unknown tool" in p.note


def test_gpt_codex_spec_is_kept_in_live_mode(monkeypatch):
    spec = {"part": "scroll wheel", "change": "1 mm taller", "photos": ["left", "garage"], "done_when": "visible"}
    gpt_says(monkeypatch, "codex_edit", {"reply": "Asking Codex.", "spec": spec})
    p = R.decide(req("the scroll wheel should be taller", TAP))
    assert p.tool == "codex_edit" and p.params["spec"]["photos"] == ["left"]


def test_gpt_failure_falls_back_to_the_rules(monkeypatch):
    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")

    def boom(*a, **k):
        raise base.AgentError("OpenAI answered 429: quota")
    monkeypatch.setattr(base, "call_tool", boom)
    p = R.decide(req("the base should be flat"))
    assert p.tool == "flatten" and p.source == "rules" and "429" in p.note
