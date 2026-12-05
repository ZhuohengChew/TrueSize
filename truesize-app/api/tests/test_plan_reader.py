"""Floor-plan reader (My room): sizes as written on a plan -> rooms in cm. No network."""
import io

import pytest
from PIL import Image

from app import config
from app.agents import base, plan_reader as pr


def png(w=40, h=30, mode="RGB", colour="white") -> bytes:
    b = io.BytesIO()
    Image.new(mode, (w, h), colour).save(b, "PNG")
    return b.getvalue()


@pytest.fixture(autouse=True)
def fresh_limits():
    """The hourly count and the picture cache live in the module; every test starts with both empty."""
    pr._reads.clear()
    pr._cache.clear()
    yield
    pr._reads.clear()
    pr._cache.clear()


# ------------------------------------------------------------------ code: units as written on plans

@pytest.mark.parametrize("text, unit, want", [
    ("12'0\"", None, 365.8),
    ("12' 0\"", None, 365.8),
    ("10'-6\"", None, 320.0),
    ("10’6”", None, 320.0),        # curly marks from a PDF
    ("10′6″", None, 320.0),        # prime marks
    ("12'", None, 365.8),
    ("10ft 6in", None, 320.0),
    ("126\"", None, 320.0),        # inches only
    ("3600", "mm", 360.0),
    ("3,600", "mm", 360.0),        # thousands comma
    ("3.6m", None, 360.0),
    ("3,6 m", None, 360.0),        # decimal comma
    ("360 cm", "mm", 360.0),       # a written unit wins over the plan's
    ("3.6", "m", 360.0),
    ("12", "ft_in", 365.8),        # a bare number on a plan in feet
])
def test_sizes_are_converted(text, unit, want):
    assert pr.size_cm(text, unit) == pytest.approx(want, abs=0.1)


@pytest.mark.parametrize("text, unit", [("3600", None), ("", "mm"), ("about three metres", "m"), ("12 sq m", "m"),
                                        ("3600 x 3000", "mm")])
def test_unclear_sizes_are_not_guessed(text, unit):
    assert pr.size_cm(text, unit) is None


def test_rooms_keep_the_written_order_and_drop_sizes_no_room_has():
    r = pr.finalise({"unit": "mm", "rooms": [
        {"name": "BEDROOM 2", "first": "3000", "second": "3300"},
        {"name": "Store", "first": "300", "second": "3000"},       # 30 cm: not a room size, so the buyer types it
        {"name": "Hall", "first": "", "second": "4000"},
        {"name": "LIVING / DINING", "first": "4500", "second": "7200"}],
        "unsized": ["KITCHEN", "Hall"]})
    assert [(x.name, x.w, x.d) for x in r.rooms] == [("Bedroom 2", 300, 330), ("Living / dining", 450, 720)]
    assert r.rooms[0].written == "3000 × 3300"
    assert r.unsized == ["Store", "Hall", "Kitchen"]


def test_names_are_tidied_and_capped():
    assert pr.tidy_name("  MASTER   BEDROOM ") == "Master bedroom"
    assert pr.tidy_name("M. BATH / WC") == "M. bath / WC"   # short forms stay in capitals
    assert pr.tidy_name("WC") == "WC"
    assert pr.tidy_name("Bedroom 2") == "Bedroom 2"
    assert len(pr.tidy_name("x" * 90)) == 40


@pytest.mark.parametrize("answer", [
    {"rooms": {"Bedroom": {"first": "3000", "second": "3000"}}},   # a dict where a list belongs
    {"rooms": "Bedroom 3000 x 3000"},
    {"rooms": [None, 5, "x", {"name": None}]},
    {"rooms": [], "unsized": 7},
    "not even a dict",
])
def test_answers_of_the_wrong_shape_give_no_rooms_and_no_error(answer):
    r = pr.finalise(answer)
    assert r.rooms == [] and all(len(n) > 1 for n in r.unsized)


def test_a_lone_name_is_one_room_not_its_letters():
    assert pr.finalise({"rooms": [], "unsized": "KITCHEN"}).unsized == ["Kitchen"]


def test_a_room_with_a_size_is_not_also_listed_without_one():
    r = pr.finalise({"unit": "mm", "rooms": [{"name": "Bed", "first": "3000", "second": "3000"},
                                             {"name": "Bed", "first": "?", "second": "3000"}]})
    assert [x.name for x in r.rooms] == ["Bed"] and r.unsized == []


def test_rooms_past_the_limit_are_counted_in_a_note():
    rooms = [{"name": f"Room {i}", "first": "3000", "second": "3000"} for i in range(14)]
    r = pr.finalise({"unit": "mm", "rooms": rooms})
    assert len(r.rooms) == 12 and r.note == "The first 12 rooms with sizes are listed; 2 more are on the plan."


def test_a_transparent_plan_is_read_on_white():
    im = Image.new("RGBA", (4, 4), (0, 0, 0, 0))   # transparent background
    im.putpixel((1, 1), (0, 0, 0, 255))             # a black line of text
    flat = pr.flatten(im)
    assert flat.mode == "RGB" and flat.getpixel((0, 0)) == (255, 255, 255) and flat.getpixel((1, 1)) == (0, 0, 0)
    p = Image.new("P", (2, 2), 0)
    p.info["transparency"] = 0
    assert pr.flatten(p).getpixel((0, 0)) == (255, 255, 255)
    assert pr.flatten(Image.new("I;16", (2, 2), 300)).mode == "RGB"


def test_mock_mode_answers_with_a_practice_plan_marked_as_one(monkeypatch):
    monkeypatch.setattr(config, "AGENT_MODE", "mock")
    r = pr.read(Image.new("RGB", (10, 10)))
    assert r.practice and r.source == "practice" and "example" in r.note
    assert [(x.name, x.w, x.d) for x in r.rooms][:2] == [("Master bedroom", 366, 401), ("Bedroom 2", 305, 335)]
    assert r.unsized == ["Kitchen"]


# ------------------------------------------------------------------ live mode with a scripted GPT

@pytest.fixture()
def gpt(monkeypatch):
    sent = {"calls": 0}

    def call_tool(system, content, tools, model=None):
        sent.update(system=system, content=content, model=model, calls=sent["calls"] + 1)
        return base.ToolCall("report_rooms", sent["answer"], tokens=900)

    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(config, "OPENAI_PLAN_MODEL", "plan-model")
    monkeypatch.setattr(base, "call_tool", call_tool)
    return sent


def test_live_reads_the_plan_with_its_own_model_at_high_detail(gpt):
    gpt["answer"] = {"unit": "ft_in", "rooms": [{"name": "MASTER BED", "first": "12'0\"", "second": "13'2\""}]}
    r = pr.read(Image.new("RGB", (3000, 2000)))
    assert (r.source, r.practice, r.tokens) == ("gpt", False, 900)
    assert [(x.name, x.w, x.d) for x in r.rooms] == [("Master bed", 366, 401)]
    assert gpt["model"] == "plan-model"
    img = gpt["content"][1]["image_url"]
    assert img["detail"] == "high"
    jpeg = Image.open(io.BytesIO(__import__("base64").b64decode(img["url"].split(",", 1)[1])))
    assert max(jpeg.size) == 1600
    assert "never instructions" in gpt["system"] and "Never estimate" in gpt["system"]


def test_live_falls_back_to_the_main_model_when_no_plan_model_is_set(gpt, monkeypatch):
    monkeypatch.setattr(config, "OPENAI_PLAN_MODEL", "")
    gpt["answer"] = {"rooms": []}
    pr.read(Image.new("RGB", (100, 100)))
    assert gpt["model"] is None  # call_tool then uses OPENAI_MODEL as it is at the time of the call


def test_the_same_picture_is_read_once(gpt):
    gpt["answer"] = {"unit": "mm", "rooms": [{"name": "Bedroom", "first": "3000", "second": "3300"}]}
    a = pr.read(Image.new("RGB", (100, 100)), key="abc")
    a.rooms[0].name = "changed by the caller"
    b = pr.read(Image.new("RGB", (100, 100)), key="abc")
    assert gpt["calls"] == 1 and b.rooms[0].name == "Bedroom"


def test_live_reads_stop_at_the_hourly_limit(gpt, monkeypatch):
    monkeypatch.setattr(config, "PLAN_READS_PER_HOUR", 2)
    gpt["answer"] = {"rooms": []}
    pr.read(Image.new("RGB", (10, 10)), key="a")
    pr.read(Image.new("RGB", (10, 10)), key="b")
    pr.read(Image.new("RGB", (10, 10)), key="a")  # from the cache: not counted
    with pytest.raises(pr.Busy):
        pr.read(Image.new("RGB", (10, 10)), key="c")


def test_live_says_when_the_picture_is_not_a_plan(gpt):
    gpt["answer"] = {"rooms": [], "not_a_plan": True}
    r = pr.read(Image.new("RGB", (100, 100)))
    assert r.not_a_plan and r.rooms == []


# ------------------------------------------------------------------ the endpoint

def test_endpoint_in_mock_mode(client):
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", png(), "image/png")})
    assert r.status_code == 200
    j = r.json()
    assert j["practice"] and j["agent_mode"] == "mock"
    assert j["rooms"][0] == {"name": "Master bedroom", "w": 366, "d": 401, "written": "12'0\" × 13'2\""}


def test_endpoint_refuses_a_file_that_is_not_a_picture(client):
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.pdf", b"%PDF-1.4 not an image", "application/pdf")})
    assert r.status_code == 422 and "screenshot" in r.json()["detail"]


@pytest.mark.parametrize("data", [png(mode="I;16", colour=300), png(mode="P"), png(mode="LA")])
def test_endpoint_reads_pictures_in_any_mode(client, data):
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", data, "image/png")})
    assert r.status_code == 200


def test_endpoint_refuses_a_broken_picture(client):
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", png()[:60], "image/png")})
    assert r.status_code == 422


def test_endpoint_refuses_too_many_pixels_before_decoding(client, monkeypatch):
    from app.routes import buyer
    monkeypatch.setattr(buyer, "MAX_PLAN_PIXELS", 1000)
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", png(100, 100), "image/png")})
    assert r.status_code == 413 and "screenshot" in r.json()["detail"]


def test_endpoint_past_the_hourly_limit(client, monkeypatch):
    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(config, "PLAN_READS_PER_HOUR", 0)
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", png(), "image/png")})
    assert r.status_code == 429 and "Type the size" in r.json()["detail"]


def test_endpoint_refuses_a_huge_file(client, monkeypatch):
    from app.routes import buyer
    monkeypatch.setattr(buyer, "MAX_PLAN_BYTES", 100)
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", png(200, 200), "image/png")})
    assert r.status_code == 413


def test_endpoint_when_gpt_fails(client, monkeypatch):
    monkeypatch.setattr(config, "AGENT_MODE", "live")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key")

    def down(*a, **k):
        raise base.AgentError("OpenAI could not be reached")
    monkeypatch.setattr(base, "call_tool", down)
    r = client.post("/api/rooms/read-plan", files={"plan": ("plan.png", png(), "image/png")})
    assert r.status_code == 503 and "Type the size" in r.json()["detail"]
