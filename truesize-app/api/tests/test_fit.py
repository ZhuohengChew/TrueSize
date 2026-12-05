"""Fit check (docs/04 phase 6): fit_calc, the fit assistant's reading of a sentence, and POST /api/products/{id}/fit.

Done when: ten sentences (cm, m, inches; two and three dimensions) give correct verdicts, and the answer never
contains a number that fit_calc did not produce.
"""
import re
from dataclasses import astuple

import pytest
from sqlmodel import Session, select

from app import config
from app.agents import base
from app.agents import fit_assistant as fa
from app.db import engine
from app.geometry import fit
from app.models import AgentEvent, Product
from test_colour_screen import SIDES, add, build_colour, upload
from test_seller_flow import ready_listing, token  # noqa: F401

PRODUCT = (1000.0, 500.0, 800.0)  # length, width, height in mm
C = 10.0


def calc(width, depth=None, height=None, product=PRODUCT):
    return fit.fit_calc(fit.Space(width, depth, height), product, C)


# ------------------------------------------------------------------------------------------- fit_calc

def test_fits_straight_with_spare_on_each_side():
    r = calc(1200, 600)
    assert (r.fits, r.turned, r.turning_helps) == (True, False, False)
    assert (r.spare_each_side, r.spare_depth, r.spare_height) == (100.0, 100.0, None)
    assert fit.answer(r) == "Fits. 10 cm spare on each side and 10 cm in depth."


def test_fits_only_when_turned():
    r = calc(900, 1200)
    assert (r.fits, r.turned, r.turning_helps, r.along_mm) == (True, True, True, 500.0)
    assert fit.answer(r) == "Fits if you turn it, with its 50 cm side along the gap. 20 cm spare on each side and 20 cm in depth."


def test_fits_neither_way_reports_the_closer_miss():
    r = calc(1016, 508)  # straight misses by 4 + 2 mm, turned by 502 mm
    assert (r.fits, r.turned, r.short_width, r.short_depth) == (False, False, 4.0, 2.0)
    assert fit.answer(r) == "Does not fit. It is 0.4 cm too wide and 0.2 cm too deep. Turning it does not help."
    r = calc(400, 2000)  # too narrow both ways; turned misses by less
    assert (r.fits, r.turned, r.short_width) == (False, True, 120.0)
    assert fit.answer(r) == "Does not fit. Turned, with its 50 cm side along the gap, it is still 12 cm too wide."


def test_width_only_and_height():
    assert calc(1020, 510).fits and not calc(1019, 510).fits  # exactly 10 mm on each side fits; 1 mm less not
    assert calc(1020, 510).spare_each_side == 10 and calc(1019, 510).short_width == 1
    assert calc(1019).turning_helps  # with no depth given, turning it always helps here
    assert calc(1200, 600, 810).fits and not calc(1200, 600, 809).fits  # 10 mm above
    r = calc(1200, 600, 750)
    assert (r.fits, r.short_height) == (False, 60.0)
    assert fit.answer(r) == "Does not fit. It is 6 cm too tall. Turning it does not help."


def test_length_is_the_longer_side_whatever_the_order():
    assert astuple(calc(900, 1200, product=(500, 1000, 800))) == astuple(calc(900, 1200))


@pytest.mark.parametrize("space,product", [((0, None, None), PRODUCT), ((25000, None, None), PRODUCT),
                                           ((1000, -5, None), PRODUCT), ((1000, None, None), (0, 500, 800))])
def test_bad_input_is_refused(space, product):
    with pytest.raises(ValueError):
        fit.fit_calc(fit.Space(*space), product, C)


# ------------------------------------------------------------------------------------------- ten sentences

TEN = [
    ("gap is 1.2 m, 60 cm deep", (1200, 600, None), "fits"),
    ("The space is 110 x 55 cm", (1100, 550, None), "fits"),
    ("47 inches wide and 24 inches deep", (1193.8, 609.6, None), "fits"),
    ("alcove 90cm wide, 120cm deep", (900, 1200, None), "turned"),
    ("only 95 cm between the bed and the wall", (950, None, None), "turned"),
    ("120 x 60 x 75 cm", (1200, 600, 750), "no"),
    ("under a 85 cm high window, 1.5 m wide", (1500, None, 850), "fits"),
    ("40 in x 20 in", (1016, 508, None), "no"),
    ("1,2 m wide gap, 0.45 m deep", (1200, 450, None), "no"),
    ("space: 2m by 1m by 2.4m", (2000, 1000, 2400), "fits"),
]
VERDICT = {"fits": (True, False), "turned": (True, True), "no": (False, None)}


def numbers_in(text: str) -> set[str]:
    """The numbers in an answer. fit.cm() always writes "<n> cm", so a digit anywhere else is a stray number."""
    assert not re.search(r"\d", re.sub(r"\d+(?:\.\d+)? cm", "", text)), text
    return set(re.findall(r"\d+(?:\.\d+)? cm", text))


def produced(r: fit.FitResult) -> set[str]:
    """Every number fit_calc produced, worded the way the answer words numbers."""
    vals = [*r.product, r.clearance_mm, r.along_mm, r.spare_each_side, r.spare_depth, r.spare_height,
            r.short_width, r.short_depth, r.short_height, *astuple(r.space)]
    return {fit.cm(v) for v in vals if v is not None}


@pytest.mark.parametrize("sentence,space,verdict", TEN)
def test_ten_sentences_give_the_right_verdict(sentence, space, verdict):
    r = fa.by_rule(sentence)
    assert (r.width, r.depth, r.height) == space
    res = calc(*space)
    fits, turned = VERDICT[verdict]
    assert res.fits is fits
    if turned is not None:
        assert res.turned is turned
    # the answer never holds a number fit_calc did not produce
    said = numbers_in(fit.answer(res))
    assert said and said <= produced(res), (said, produced(res))


@pytest.mark.parametrize("sentence", ["will it fit in my room?", "60 cm deep", "about 3 x 2"])
def test_no_width_is_found(sentence):
    assert fa.by_rule(sentence).width is None
    assert not re.search(r"\d", fit.NEED_WIDTH)  # the "ask again" answer holds no number at all


def test_reader_odd_spellings():
    assert fa.by_rule("1,200 mm gap").width == 1200
    assert fa.by_rule('a 60" wide nook').width == 1524
    assert fa.by_rule("24 inch deep, 47 in wide").dims() == {"width": 1193.8, "depth": 609.6, "height": None}
    assert fa.by_rule("width 120 cm, depth 60 cm, height 90 cm").dims() == {"width": 1200, "depth": 600, "height": 900}


# ------------------------------------------------------------------------------------------- the endpoint

def live_listing(client, box_glb):
    pid = ready_listing(client, box_glb)
    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"
    return pid


def test_fit_endpoint_reads_a_sentence_or_the_boxes(client, box_glb):
    pid = live_listing(client, box_glb)  # the seller's box is 400 x 200 x 100 mm
    url = f"/api/products/{pid}/fit"
    d = client.post(url, json={"question": "gap is 45 cm, 30 cm deep"}).json()
    assert d["product_mm"] == {"length": 400.0, "width": 200.0, "height": 100.0}
    assert (d["fits"], d["turned"], d["source"]) == (True, False, "mock")
    assert d["space_mm"] == {"width": 450.0, "depth": 300.0, "height": None}
    assert d["spare_mm"] == {"each_side": 25.0, "depth": 100.0, "height": None}
    assert d["answer"] == "Fits. 2.5 cm spare on each side and 10 cm in depth." and d["clearance_mm"] == 10

    d = client.post(url, json={"question": "ignored", "space_mm": {"width": 300, "depth": 450}}).json()
    assert (d["fits"], d["turned"], d["turning_helps"], d["source"]) == (True, True, True, "form")

    d = client.post(url, json={"question": "will it fit in my room?"}).json()
    assert (d["fits"], d["spare_mm"], d["answer"]) == (None, None, fit.NEED_WIDTH)

    assert client.post(url, json={}).status_code == 422
    assert client.post(url, json={"space_mm": {"width": 50000}}).status_code == 422
    assert client.post(url, json={"question": "x" * 301}).status_code == 422

    with Session(engine()) as s:
        events = s.exec(select(AgentEvent).where(AgentEvent.agent == "fit_assistant")).all()
    assert [e.decision for e in events][:2] == ["Fit check: Fits. 2.5 cm spare on each side and 10 cm in depth.",
                                                "Fit check: Fits if you turn it, with its 20 cm side along the gap. "
                                                "5 cm spare on each side and 5 cm in depth."]
    assert "ignored" not in "".join(e.detail_json for e in events)  # numbers are logged, not the buyer's text


def test_fit_endpoint_uses_the_colour_on_screen(client, box_glb):
    pid = ready_listing(client, box_glb)
    cid = add(client, pid)
    for v in SIDES:
        upload(client, pid, v, cid)
    build_colour(client, box_glb, pid, cid)
    assert client.post(f"/api/seller/products/{pid}/publish").json()["status"] == "live"
    url = f"/api/products/{pid}/fit"
    d = client.post(url, json={"question": "45 cm gap", "variant_id": cid}).json()
    assert d["fits"] is True and d["product_mm"]["length"] == 400.0
    assert client.post(url, json={"question": "45 cm gap", "variant_id": 999}).status_code == 404
    other = ready_listing(client, box_glb)
    assert client.post(f"/api/products/{other}/fit", json={"question": "45 cm gap"}).status_code == 404  # not live


def test_fit_needs_a_stated_size(client, box_glb):
    pid = live_listing(client, box_glb)
    with Session(engine()) as s:  # a listing with no measured size: its model only shows the shape
        p = s.get(Product, pid)
        p.length_mm = p.width_mm = p.height_mm = None
        s.add(p); s.commit()
    assert client.post(f"/api/products/{pid}/fit", json={"question": "45 cm gap"}).status_code == 409


# ------------------------------------------------------------------------------------------- live mode

@pytest.fixture()
def gpt(monkeypatch):
    class Fake:
        answer = {}

    def call_tool(system, content, tools):
        if isinstance(Fake.answer, Exception):
            raise Fake.answer
        return base.ToolCall("report_space", dict(Fake.answer), tokens=120)

    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(base, "call_tool", call_tool)
    return Fake


def test_gpt_reading_is_converted_by_code(gpt):
    gpt.answer = {"width": {"value": 1.2, "unit": "m"}, "depth": {"value": 60, "unit": "cm"}}
    r = fa.read("the gap is one point two... I mean 1.2 m, and 60 cm deep")
    assert (r.dims(), r.source, r.tokens, r.note) == ({"width": 1200, "depth": 600, "height": None}, "gpt", 120, None)


def test_a_number_gpt_invents_is_dropped(gpt):
    gpt.answer = {"width": {"value": 120, "unit": "cm"}, "height": {"value": 90, "unit": "cm"}}
    r = fa.read("gap is 120 cm")
    assert r.dims() == {"width": 1200, "depth": None, "height": None} and "height" in r.note


def test_gpt_failure_falls_back_to_code_rules(gpt):
    gpt.answer = base.AgentError("OpenAI answered 500: boom")
    r = fa.read("gap is 1.2 m, 60 cm deep")
    assert (r.dims(), r.source) == ({"width": 1200, "depth": 600, "height": None}, "rules") and "500" in r.note
