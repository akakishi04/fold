"""V5-B temporal prediction, fit offline on binary sequences and evaluated online."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np
import torch

from fold_lm.v05_benchmarks.stream_model import CORES, Predictor
from tools import stream_switch as sim
from tools.check_learning import save
from tools.formation_bank_development import setup
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import checkpoint

DOMAIN = "stream-learning-v1"
SEEDS = tuple(range(948001, 948361))
INITS = (948501, 948502, 948503)
TRAIN = 948601
STEPS, BATCH, WIDTH = 120, 64, 16


def training(seed, steps=STEPS, batch=BATCH, width=WIDTH):
    rng = np.random.default_rng(seed)
    switches = rng.random((steps, batch, width+1)) < .1
    switches[:, :, 0] = rng.random((steps, batch)) < .5
    good = switches.astype(np.int64).cumsum(axis=-1) % 2
    answers = rng.random(good.shape) < np.where(good, .8, .2)
    return torch.from_numpy(answers.astype(np.int64))


def fit(folder, audit, core, init, answers):
    torch.manual_seed(init)
    model = Predictor(core)
    opt = torch.optim.AdamW(model.parameters(), lr=.004, weight_decay=0.)
    losses = []
    for x in answers:
        opt.zero_grad(set_to_none=True)
        logits = model(x[:, :-1])
        loss = torch.nn.functional.binary_cross_entropy_with_logits(logits, x[:, 1:].float())
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()
        losses.append(loss.item())
    name = f"{core}{init}"
    record = dict(name=name, init=init, core=core, loss=losses, **model.costs(),
                  **checkpoint(folder/(name+".pt"), model, audit))
    return model.eval().requires_grad_(False), record


class Filter:
    """Fixed two-state predictor with the training process parameters."""

    def __init__(self):
        self.enabled = True
        self.prior = .5

    def observe(self, confirmed):
        if type(confirmed) is not bool:
            raise ValueError("expected binary confirmation")
        like = .8 if confirmed else .2
        good = like*self.prior
        bad = (1.-like)*(1.-self.prior)
        self.prior = .1+.8*good/(good+bad)
        self.enabled = self.prior >= .5


class Learned:
    """Training has ended. Only the working slot persists between observations."""

    def __init__(self, model):
        self.enabled = True
        self.model = model
        self.state = model.initial(1)

    @torch.inference_mode()
    def observe(self, confirmed):
        if type(confirmed) is not bool:
            raise ValueError("expected binary confirmation")
        self.state = self.model.update(self.state, torch.tensor([int(confirmed)]))
        self.enabled = self.model.predict(self.state).item() >= 0.


def evaluate(cases, models, length=sim.LENGTH):
    if not cases or len(cases) % length or length % 6:
        raise ValueError("need complete streams with six equal blocks")
    schedules = sim.scenarios(length)
    schedules["fast"] = ["drop1" if i//(length//6) % 2 == 0 else "drop3" for i in range(length)]
    w = length//6
    schedules["shift"] = ["drop1"]*w+["drop3"]*(3*w)+["drop1"]*(2*w)
    rows = []
    for pos in range(0, len(cases), length):
        batch = cases[pos:pos+length]
        coins = sim.schedule(948800+pos//length, length)
        for scenario, kinds in schedules.items():
            results = {k: sim.simulate(batch, kinds, coins, sim.ARMS[k])
                       for k in ("fixed", "static", "last", "quarter")}
            results["always"] = sim.simulate(batch, kinds, coins, ("always", 25, 25, False))
            controls = {"filter": Filter(), **{n: Learned(m) for n, m in models.items()}}
            for name, gate in controls.items():
                results[name] = sim.simulate(batch, kinds, coins, sim.ARMS["quarter"], gate)
            observed = {tuple((i, y) for _, i, y in r["trace"])
                        for n, r in results.items() if n not in ("fixed", "static")}
            if len(observed) != 1:
                raise ValueError("unpaired acquisitions")
            rows.append(dict(stream=pos//length, scenario=scenario, kinds=kinds,
                             schedule=binding(coins), results=results))
    return rows


def run(folder=None):
    audit = folder is not None
    start, head = clock(), head_sha()
    folder = setup(folder, DOMAIN)
    train = training(TRAIN)
    models, trained = {}, []
    for init in INITS:
        for core in CORES:
            model, result = fit(folder, audit, core, init, train)
            models[result["name"]] = model
            trained.append(result)
    tables, cases = sim.inputs.generate(SEEDS)
    rows = evaluate(cases, models)
    payload = dict(experiment_id=DOMAIN, tables=tables, seeds=SEEDS, rows=rows, trained=trained,
                   training=dict(seed=TRAIN, shape=list(train.shape), digest=binding(train.numpy())),
                   active_modules=list(CORES)+["filter", "last", "quarter", "always", "fixed", "static"],
                   internal_steps="two core calls per observation for each learned predictor",
                   length=sim.LENGTH, cost=sim.COST, simulated_observations="20 plus zero or one",
                   coverage="all 16 targets per table in six schedules",
                   known_deviations=["synthetic sequences for training", "hand-built proposals", "assumed cost"],
                   sources=sources(__file__, "stream-learning-protocol.md"))
    save(folder, audit, start, head, payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
