"""Check the browser's fit results against the local app's geometry and answer."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
from app.geometry.fit import Space, answer, as_json, fit_calc  # noqa: E402


def test_showcase_fit():
    sizes = [(1000, 600, 800), (600, 1000, 800), (1000.25, 600.75, 800.5)]
    spaces = [
        Space(1020, 610, 810),  # fits at the clearance limit
        Space(820, 1010, 900),  # only fits when turned
        Space(800, 900, 700),  # both fail, with different shortfalls
        Space(1100),          # unknown depth and height
        Space(1019.5, 609.75, 809.75),  # fractional millimetres and exact ties
        Space(1, 1, 1),
    ]
    cases = [(vars(space), size, 10) for space in spaces for size in sizes]
    script = """
import { readFileSync } from 'node:fs';
import { showcaseFit } from './lib/showcase-fit.ts';
console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(args => showcaseFit(...args))));
"""
    result = subprocess.run(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
        cwd=ROOT / "web", input=json.dumps(cases), text=True, capture_output=True, check=True,
    )
    for (space, size, clearance), actual in zip(cases, json.loads(result.stdout), strict=True):
        expected = fit_calc(Space(**space), size, clearance)
        assert actual == {**as_json(expected), "answer": answer(expected), "source": "form"}
