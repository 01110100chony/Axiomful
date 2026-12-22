"""Build an offline sensitivity demo from the portable verifier and the five saved records."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "examples/recognition"
V = runpy.run_path(str(ROOT / "standalone/recognition.py"))


def records():
    source = json.loads((ROOT / "results/recognition/replay.json").read_bytes())
    profiles = json.loads((Path(__file__).with_name("protocol.json")).read_bytes())["profiles"]
    result = []
    for name, profile, x, label, initial in [
        ("recovery", "up", 60, "Upward distortion", 25),
        ("partial", "partial", 50, "Partial recognition", 75),
        ("recognized", "recognized", 50, "Full recognition", 100),
        ("down", "down_partial", 40, "Downward distortion", 75),
        ("asymmetric", "asymmetric", 60, "Different recognition rates", 75),
    ]:
        proof = V["core"].load(EX / (name + ".json"))
        report = V["inspect"](proof, EX / "plan.csv", EX / (name + ".csv"))
        probe = source[f"{profile}/{x}"]
        if proof["counts"] != probe["counts"][0] or report["control_alert"] != probe["alert"][0]:
            raise ValueError("fixture mismatch")
        recognition = next(p["recognition"] for p in profiles if p["id"] == profile)
        curve = []
        for k in range(101):
            interval = V["project"](proof["bands"], F(k, 100))
            if interval is None:
                raise ValueError("demo expects nonempty sets")
            a, b = interval
            curve.append(
                [(a * 10000) // 1, -((-b * 10000) // 1), str(a), str(b), V["decide"](interval)]
            )
        result.append(
            dict(
                name=name,
                label=label,
                x=x,
                recognition=recognition,
                initial=initial,
                alert=report["alert_cycle"],
                curve=curve,
                counts=proof["counts"],
            )
        )
    return result


def render():
    template = Path(__file__).with_name("sensitivity.html.in").read_text(encoding="utf8")
    return template.replace("{{records}}", json.dumps(records(), separators=(",", ":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    path = args.folder / "sensitivity.html"
    data = render()
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    elif path.read_bytes() != data.encode():
        raise ValueError("sensitivity display changed")
