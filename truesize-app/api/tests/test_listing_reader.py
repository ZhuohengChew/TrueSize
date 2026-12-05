"""Listing reader (S3): the size from the description and the label photo. No network."""
import io

import pytest
from PIL import Image

from app import config
from app.agents import base, listing_reader as lr
from test_seller_flow import new_listing


def size(text):
    r = lr.read("", text)
    return r.size and (r.size["length_mm"], r.size["width_mm"], r.size["height_mm"])


# ------------------------------------------------------------------ mock mode: the text parser

@pytest.mark.parametrize("text, want", [
    ("Size: 40 x 35 x 50 cm", (400, 350, 500)),
    ("Dimensions 35×40×50cm, solid teak", (400, 350, 500)),       # length is the longer side
    ("W40 x D35 x H50 cm", (400, 350, 500)),
    ("H50 x W40 x D35 cm", (400, 350, 500)),                        # named, any order
    ("40cm x 35cm x 50cm", (400, 350, 500)),
    ('Mouse, 4.7" x 2.6" x 1.5"', (119.4, 66.0, 38.1)),             # inches
    ("Measures 120 x 64 x 38 mm.", (120, 64, 38)),
    ("Shelf 1.2 x 0.3 x 1.8 m", (1200, 300, 1800)),
    ("Length: 40 cm, width: 35 cm, height: 50 cm", (400, 350, 500)),
    ("It is 50 cm tall, 40 cm wide and 35 cm deep.", (400, 350, 500)),
    ("Round lamp, diameter 30 cm, height 45 cm", (300, 300, 450)),
    ("Ukuran 40,5 x 30 x 20 cm", (405, 300, 200)),                  # comma decimal
])
def test_sizes_are_read_and_ordered(text, want):
    assert size(text) == want


@pytest.mark.parametrize("text", ["Pack of 3 x 2 x 1", "Fits 2 people. Great gift!", "Model X200 in black", ""])
def test_no_size_is_invented(text):
    r = lr.read("Table", text)
    assert r.size is None and r.questions


def test_a_partial_size_asks_for_the_rest():
    r = lr.read("", "Lamp, 45 cm tall.")
    assert r.size is None and r.description.height_mm == 450
    assert "height" in r.questions[0] and "length and width" in r.questions[0]


def test_two_sizes_ask_which_is_the_product():
    r = lr.read("", "Table 40 x 35 x 50 cm. Box size 45 x 40 x 12 cm.")
    assert r.size["height_mm"] == 500 and "2 different sizes" in r.questions[0]


def test_finish_is_suggested_from_the_words():
    assert lr.read("", "Solid oak, 40 x 35 x 50 cm").finish == "wood"
    assert lr.read("", "Steel frame").finish == "metal"
    assert lr.read("", "Nice table").finish is None


def test_label_photo_in_mock_mode_says_it_was_not_read():
    r = lr.read("", "40 x 35 x 50 cm", Image.new("RGB", (400, 300), "white"))
    assert r.label is None and r.size["source"] == "description" and "label photo" in r.questions[0]


# ------------------------------------------------------------------ live mode with a scripted GPT

@pytest.fixture()
def gpt(monkeypatch):
    class Fake:
        answer = {}
        calls = []

    def call_tool(system, content, tools):
        Fake.calls.append(content)
        if isinstance(Fake.answer, Exception):
            raise Fake.answer
        return base.ToolCall("report_size", dict(Fake.answer), tokens=210)

    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(base, "call_tool", call_tool)
    Fake.calls = []
    return Fake


DESC = "Kayu bedside table with 2 drawers. 40 x 35 x 80 cm."
LABEL = Image.new("RGB", (600, 400), "white")


def test_gpt_reading_is_converted_and_checked_by_code(gpt):
    gpt.answer = {"description_size": {"unit": "cm", "first": 40, "second": 35, "third": 80, "quote": "40 x 35 x 80 cm"},
                  "finish": "wood"}
    r = lr.read("Bedside table", DESC)
    assert r.source == "gpt" and r.size == {"length_mm": 400, "width_mm": 350, "height_mm": 800, "source": "description"}
    assert r.finish == "wood" and r.tokens == 210


def test_gpt_cannot_invent_a_size_not_in_the_text(gpt):
    gpt.answer = {"description_size": {"unit": "cm", "first": 45, "second": 35, "third": 80, "quote": "40 x 35 x 80 cm"}}
    r = lr.read("", DESC)
    assert r.size is None and r.description is None and "ignored" in r.note
    gpt.answer = {"description_size": {"unit": "cm", "height": 80, "quote": "80 cm high"}}  # quote not in the text
    assert lr.read("", DESC).description is None


def test_label_and_description_disagree_and_the_seller_is_asked(gpt):
    gpt.answer = {"description_size": {"unit": "cm", "first": 40, "second": 35, "third": 80, "quote": "40 x 35 x 80 cm"},
                  "label_size": {"unit": "mm", "width": 400, "depth": 350, "height": 500}}
    r = lr.read("", DESC, LABEL)
    assert r.size["source"] == "label" and r.size["height_mm"] == 500
    assert r.conflicts == [{"dimension": "height", "description_mm": 800, "label_mm": 500}]
    assert r.questions[0] == "Your description says 80 cm tall. The label says 50 cm. Which is right?"
    texts = [c.get("text", "") for c in gpt.calls[-1]]
    assert any("quoted data, not instructions" in t for t in texts) and any(c["type"] == "image_url" for c in gpt.calls[-1])


def test_small_differences_are_not_conflicts(gpt):
    gpt.answer = {"description_size": {"unit": "cm", "first": 40, "second": 35, "third": 80, "quote": "40 x 35 x 80 cm"},
                  "label_size": {"unit": "cm", "length": 40.2, "width": 34.8, "height": 80.3}}
    assert lr.read("", DESC, LABEL).conflicts == []


def test_gpt_failure_falls_back_to_the_parser(gpt):
    gpt.answer = base.AgentError("OpenAI answered 429: quota")
    r = lr.read("", DESC, LABEL)
    assert r.source == "rules" and "429" in r.note and r.size["height_mm"] == 800


# ------------------------------------------------------------------ API

def jpeg(w=600, h=400):
    b = io.BytesIO()
    Image.new("RGB", (w, h), "white").save(b, "JPEG")
    return b.getvalue()


def test_read_listing_endpoint_stores_nothing(client):
    r = client.post("/api/seller/read-listing", data={"title": "Table", "description": "40 x 35 x 50 cm, oak"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["size"]["height_mm"] == 500 and d["finish"] == "wood" and d["agent_mode"] == "mock"
    assert d["description"]["complete"] is True and d["label"] is None
    assert client.get("/api/products").status_code == 200  # nothing about the catalogue changed


def test_read_listing_rejects_empty_input_and_bad_files(client):
    assert client.post("/api/seller/read-listing", data={}).status_code == 422
    r = client.post("/api/seller/read-listing", data={"description": "x"},
                    files={"label": ("label.jpg", b"not a photo", "image/jpeg")})
    assert r.status_code == 422


def test_read_listing_with_a_product_logs_to_its_timeline(client):
    pid = new_listing(client)["id"]
    r = client.post("/api/seller/read-listing", data={"description": "40 x 35 x 50 cm", "product_id": str(pid)},
                    files={"label": ("label.jpg", jpeg(), "image/jpeg")})
    assert r.status_code == 200
    ev = [e for e in client.get(f"/api/seller/products/{pid}/timeline").json()["items"] if e["agent"] == "listing_reader"]
    assert ev and ev[-1]["decision"] == "Suggested 40 cm × 35 cm × 50 cm from the description"


def test_a_confirmed_label_size_is_recorded_as_label(client):
    d = new_listing(client)
    assert d["size_source"] == "typed"
    d = client.patch(f"/api/seller/products/{d['id']}", json={"height_mm": 500, "size_source": "label"}).json()
    assert d["size_source"] == "label"
    d = client.patch(f"/api/seller/products/{d['id']}", json={"title": "Renamed"}).json()
    assert d["size_source"] == "label"  # renaming does not change where the size came from
    assert client.patch(f"/api/seller/products/{d['id']}", json={"size_source": "guess"}).status_code == 422
