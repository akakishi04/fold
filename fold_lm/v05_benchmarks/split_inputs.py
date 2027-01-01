"""Fresh seeds and wiring namespaces for V5-B split replay development only."""
from . import replay_inputs as source
from .c371_route_data import _wiring


DOMAIN = "split-replay-development-v1"
SEEDS = (915101, 915102, 915103)
STAGES = ("FIT", "CAL", "DEV", "CHECK")


def generate(seed, stage):
    if type(seed) is not int or seed not in SEEDS or stage not in STAGES:
        raise ValueError("unregistered split replay development coordinate")
    sizes, families, count, size = source._STAGES[stage]
    for n in sizes:
        for wiring_id in range(count):
            wiring = _wiring(f"{DOMAIN}/{stage}/{wiring_id}", seed, n)
            for depth in source.DEPTHS:
                for template in source.TEMPLATES:
                    key = dict(seed=seed, stage=stage, n=n, wiring_id=wiring_id,
                               depth=depth, template=template)
                    # Preserve v1 common-random-number pairing. The seed itself
                    # is part of every stream key, including case identity.
                    yield from source._paired(key, wiring, families, size)
