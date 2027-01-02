"""V5-B partial counterfactuals sharing all probes with the symbol world."""
from __future__ import annotations

import numpy as np

from . import unseen_inputs as data, unseen_symbol_inputs as symbol


KINDS = ("drop1", "drop2", "drop3", "thin")


def stress(seed, repeat, family, base, blocks):
    """Restore original values at selected untouched locations.

    Select locations independently of their values. Some restorations can
    leave the answer unchanged if the symbol world already kept that cell.
    """
    table, cells = np.asarray(base), np.asarray(blocks)
    shared = next(t for name, t in symbol.worlds(seed, repeat, family, table, cells)
                  if name == "symbol")
    untouched = cells[12:]
    order = data.rng(seed, repeat, family, "check-v1/blocks").permutation(4)
    thin = data.rng(seed, repeat, family, "check-v1/cells").permutation(16)[:8]
    for count, name in enumerate(KINDS, start=1):
        selected = (untouched.reshape(-1, 2)[thin] if name == "thin"
                    else untouched[order[:count]].reshape(-1, 2))
        ix = tuple(selected.T)
        truth = shared.copy()
        truth[ix] = table[ix]
        yield name, truth
