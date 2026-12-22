"""Recompute paired estimates from the archived audit using only Python."""

import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A = U["A"]
require = A["require"]


def checked(folder):
    rows, meta = A["read"](folder)
    s = U["summarize"](rows, meta)
    require(s == json.loads((folder / "summary.json").read_bytes()), "different summary")
    rerun = json.loads((folder / "reproduction.json").read_bytes())
    cc = json.loads((folder / "crosscheck.json").read_bytes())
    require(
        rerun["identical_records"] == cc["subjects"] == meta["trials"]
        and rerun["sha256"] == {k: v["records_sha256"] for k, v in meta["cells"].items()}
        and cc["repeat_pairs"] == s["external_pairs"]
        and cc["first_parity"] == meta["terminals"]
        and cc["repeat_certificates"] == 4 * len(meta["cells"])
        and cc["max_inference_error"] < 1e-9,
        "incomplete replication",
    )
    return s, meta


def main(folder):
    s, m = checked(folder)
    print(
        f"{m['trials']} subjects | {s['gate']['n']} eligible | {s['external_pairs']} external repeat pairs"
    )
    print(f"{m['verified']} verified certificates in main audit | {m['failures']} failures")
    print("Forecast        MC variance    residual MSE     action gain (pp)")
    for k, u in s["predictive"]["models"].items():
        g = u["gain"]
        print(
            f"{k:13s} {g['simulation']:11.6f} {g['residual']:15.6f} {100 * u['policy_gain']:16.3f}"
        )
    for key in ("residual", "policy"):
        print(key, "contrasts in natural units | simultaneous approximate intervals")
        for label, e in s["inference"][key].items():
            flag = "" if e["inferential"] else " (sparse, descriptive)"
            print(f"{label:21s} {e['estimate']:+.6f} [{e['low']:+.6f}, {e['high']:+.6f}]{flag}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/misspecification")
