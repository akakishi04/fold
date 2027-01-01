"""Supplementary end-to-end DEV measurement of the specialized selector.

Use the next 15 rows per cell, disjoint from the original timing sample.
The original quality, timing, and advancement decisions remain unchanged.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import uuid

import numpy as np

from tools import replay_value_cost as cost
from tools import replay_value_development as run


def additional(cell, model, flags):
    size = run.timing.SAMPLE
    take = slice(size, 2*size)
    part = dict(cell, **{k: cell[k][take] for k in ("incoming", "features", "orders", "outer")})
    masks = {k: flags[k][take] for k in ("dual", "simple", "learned")}
    policy = SimpleNamespace(simple=model.simple,
                             learned=cost.compile_rule(model, cell["n"], cell["depth"]))
    rows, setup = run.timing.measure(part, policy, masks)
    for row in rows:
        row["i"] += size
    return dict(**{k: cell[k] for k in ("seed", "stage", "family", "wiring_id", "depth",
                                        "template", "n", "digest")}, timings=rows, setup=setup)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    source = cost.audit.audit(folder)["original_sha256"]
    manifest = json.loads((folder/"manifest.json").read_bytes())
    cells = []
    for record in manifest["seeds"]:
        seed = record["seed"]
        model = run.value.Policy.restore(json.loads((folder/f"{seed}-policy.json").read_bytes()))
        with np.load(folder/f"{seed}-DEV.npz", allow_pickle=False) as data:
            flags = {k: data[k] for k in ("dual", "simple", "learned")}
        digests = []
        offset = 0
        for cell in run.inputs.generate(seed, "DEV"):
            count = len(cell["incoming"])
            digests.append(cell["digest"])
            cells.append(additional(cell, model, {a: mask[offset:offset+count] for a, mask in flags.items()}))
            offset += count
        if run._binding(digests) != record["dev"]["inputs_sha256"] or offset != len(flags["dual"]):
            raise ValueError("timing input mismatch")
    target = run.ROOT / "runs" / ("specialized-replay-" + uuid.uuid4().hex)
    target.mkdir(parents=True)
    output = run.reporting.timing(cells)
    paths = (Path(__file__), Path(cost.__file__), Path(run.timing.__file__))
    raw = dict(original=source, cells=cells, summary=output, stage="secondary DEV timing",
               sources={p.name: sha256(p.read_bytes()).hexdigest() for p in paths})
    run._store(target / "timing.json", raw)
    print(target, flush=True)
    print(json.dumps(output))


if __name__ == "__main__":
    main()
