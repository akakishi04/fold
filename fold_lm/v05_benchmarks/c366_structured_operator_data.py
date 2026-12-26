"""Fresh, independent C366 TEST and RETENTION cases without supplied answers."""
from __future__ import annotations

import sys

from . import c364_factor_graph as graph
from . import c364_operator_data as reference
from . import c366_structured_operator_contract as c


def finalize(log_table, exterior):
    """One complete query on all retained variables with the original exterior."""
    return reference.finalize(log_table, exterior)


def _case(cfg, seed, split, motif, depth, template, index):
    key = dict(domain=cfg["domain"], seed=seed, split=split, motif=motif,
               depth=depth, template=template, index=index)
    identifier = c.digest(key)
    features = graph.generate_features(f"{cfg['domain']}|{split}|{identifier}", seed, depth, motif)
    exterior = reference.outer_log_factor(cfg["domain"], split, identifier, template, index)
    features.setflags(write=False)
    exterior.setflags(write=False)
    choices = reference.PORT_PERMUTATIONS
    orders = [list(choices[int(c.digest(dict(case_id=identifier, step=i)), 16) % len(choices)])
              for i in range(depth - 1)]
    return dict(id=identifier, features=features, outer=exterior, permutations=orders, **key)


def build_dataset(config):
    cfg = c.validate_configuration(config)
    c.require(cfg["fixture"] or sys.platform == "win32", "native C366 population requires Windows")
    cells = [("TEST", motif, depth, template, cfg["cases_per_template"])
             for motif in c.MOTIFS for depth in c.DEPTHS for template in c.TEST_TEMPLATES]
    cells.extend(("RETENTION", motif, 1, "unary", cfg["retention_count"]) for motif in c.MOTIFS)
    cases, descriptors, splits = {}, [], []
    for seed in cfg["seeds"]:
        items = [_case(cfg, seed, split, motif, depth, template, index)
                 for split, motif, depth, template, count in cells for index in range(count)]
        cases[seed] = items
        for split in ("TEST", "RETENTION"):
            block = [dict(reference._case_descriptor(case), seed=seed, index=case["index"])
                     for case in items if case["split"] == split]
            descriptors.extend(block)
            splits.append(dict(seed=seed, split=split, cases=len(block), sha256=c.digest(block)))
    c.require(len(descriptors) == len({row["id"] for row in descriptors})
              == c.expected_work(cfg, "verifier")["tasks"] // len(c.ARMS),
              "unique complete deterministic population")
    record = dict(schema="fold-c366-dataset-v1", configuration=cfg,
                  specification_sha256=c.digest(c.specification()),
                  feature_generator=graph.GENERATOR_VERSION,
                  exterior_generator=reference.OUTER_VERSION,
                  edges={motif: [list(edge) for edge in graph.MOTIFS[motif]] for motif in c.MOTIFS},
                  splits=splits, cases=descriptors)
    return dict(cases=cases, configuration=cfg, record=record, binding=c.digest(record))


def arm_order(seed_index, case_index, pass_index):
    shift = (seed_index + case_index + pass_index) % len(c.ARMS)
    return c.ARMS[shift:] + c.ARMS[:shift]
