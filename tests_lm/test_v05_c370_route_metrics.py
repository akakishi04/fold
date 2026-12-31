"""Invented log tables only. No experiment data or kernel calls."""
import json
import math
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c370_route_metrics as metrics


def _case(key="a", depth=1, template="pair_cycle"):
    return dict(id=key, depth=depth, template=template, outer=np.zeros(8))


def _row(case, *weights, marginal=(.5, .25, .75)):
    # Earlier tables have a different winner. log Z must never enter a decision.
    previous = [0.] * 7 + [5000.]
    final = np.log([*weights] + [1.] * (8 - len(weights)))
    return np.array(previous * (case["depth"] - 1) + final.tolist() + list(marginal) + [9000.])


def _score(*examples):
    cell = dict(seed=123, n=12, family="invented", cases=[case for case, *_ in examples])
    primary = {(case["id"], arm): row for case, *rows in examples
               for arm, row in zip(("cutset", "product", "routed"), rows, strict=True)}
    return metrics.score_cell(cell, primary)


class RouteMetricsTests(unittest.TestCase):
    def test_routed_flags_describe_final_output_while_reroutes_use_proposal(self):
        a, b = _case(), _case("b", 4, "triple")
        best = _row(a, 4, 1)
        close = _row(a, 1, 1.01, marginal=(.49, .25, .75))
        missed = _row(b, 1, 3, marginal=(.5, .26, .49))
        result = _score((a, best, close, best), (b, _row(b, 3, 1), missed, missed))
        group = result["all"]
        self.assertEqual(group["paired"], dict(product_only=1, routed_only=0, both=1, neither=0))
        self.assertEqual(group["reroutes"], 1)
        self.assertEqual(group["routed"]["flagged"], 0)
        self.assertEqual(group["bit_fixed"], 1)
        self.assertEqual(group["bit_introduced"], 0)
        self.assertEqual(group["product"]["missed_flips"], group["routed"]["map_flips"])
        self.assertEqual(result["by_depth"]["4"]["reroutes"], 0)
        self.assertEqual(result["by_depth"]["1"]["reroutes"], 1)
        index, gap = metrics.rank(b, missed)
        self.assertEqual(index, 1)
        self.assertAlmostEqual(gap, .2)

    def test_paired_flips_regret_marginal_counts_and_local_flags(self):
        a, b = _case(), _case("b", 2, "triple")
        c, d = _case("c", 4, "concentrated"), _case("d", 2)
        result = _score(
            (a, _row(a, 2, 2), _row(a, 1, 4, marginal=(.49, .5, .6)), _row(a, 2, 2)),
            (b, _row(b, 1.2), _row(b, 2), _row(b, 1, 1.01, marginal=(.6, .3, .49))),
            (c, _row(c, 4, 2), _row(c, 1, 1, 4), _row(c, 1, 4)),
            (d, _row(d, 2), _row(d, 1.01, marginal=(.6, .5, .49)), _row(d, 2)))
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual((result["seed"], result["n"], result["family"]), (123, 12, "invented"))
        all_cases = result["all"]
        self.assertEqual(all_cases["cases"], 4)
        self.assertEqual(all_cases["paired"], dict(product_only=1, routed_only=1, both=1, neither=1))
        product, routed = all_cases["product"], all_cases["routed"]
        self.assertEqual(product["map_flips"], 2)
        self.assertEqual(product["bit_flips"], [1, 2, 1])
        self.assertEqual(product["any_bit_flips"], 2)
        self.assertEqual(product["flagged"], 1)  # A correct but close decision.
        self.assertEqual(product["missed_flips"], 2)
        for name in ("regret_sum", "regret_max", "missed_regret_max"):
            self.assertAlmostEqual(product[name], 3 / 12)
        self.assertEqual(routed["map_flips"], 2)
        self.assertEqual(routed["bit_flips"], [0, 0, 1])
        self.assertEqual(routed["any_bit_flips"], 1)
        self.assertEqual(routed["flagged"], 2)
        self.assertEqual(routed["missed_flips"], 1)
        self.assertAlmostEqual(routed["regret_sum"], 0.2 / 8.2 + 2 / 12)
        self.assertAlmostEqual(routed["regret_max"], 2 / 12)
        self.assertAlmostEqual(routed["missed_regret_max"], 2 / 12)
        primary = result["nonconcentrated"]
        self.assertEqual(primary["cases"], 3)
        self.assertEqual(primary["product"]["missed_flips"], 1)
        self.assertEqual(primary["product"]["missed_regret_max"], 0.0)
        self.assertEqual(primary["routed"]["missed_flips"], 0)
        self.assertAlmostEqual(primary["routed"]["regret_sum"], .2 / 8.2)
        self.assertEqual(result["by_depth"]["2"]["cases"], 2)
        self.assertEqual(result["by_depth"]["4"], result["by_template"]["concentrated"])
        bins = result["by_exact_gap"]
        self.assertEqual(bins["0.01_to_0.05"], result["by_template"]["triple"])
        self.assertEqual(bins["lt_0.01"], result["by_depth"]["1"])
        self.assertEqual(bins["ge_0.05"]["cases"], 2)
        for dimension in ("by_exact_gap", "by_depth", "by_template"):
            groups = result[dimension].values()
            self.assertEqual(sum(group["cases"] for group in groups), 4)
            for key, count in all_cases["paired"].items():
                self.assertEqual(sum(group["paired"][key] for group in groups), count)

    def test_outer_at_final_step_common_offsets_and_empty_groups(self):
        case = _case(depth=4, template="concentrated")
        case["outer"][6] = 3.
        rows = [_row(case, 9), _row(case, 25), _row(case, 2)]
        for row, shift in zip(rows, (1000., -2000., 3000.), strict=True):
            row[-12:-4] += shift
            row.setflags(write=False)
        result = _score((case, *rows))
        product = result["all"]["product"]
        self.assertEqual(product["map_flips"], 1)
        self.assertAlmostEqual(product["regret_sum"], (math.exp(3) - 9) / (math.exp(3) + 15))
        self.assertEqual(result["all"]["routed"]["map_flips"], 0)
        empty = result["nonconcentrated"]
        self.assertEqual(empty["cases"], 0)
        self.assertEqual(empty, result["by_depth"]["1"])
        self.assertEqual(empty, result["by_template"]["triple"])
        self.assertEqual(empty, result["by_exact_gap"]["lt_0.01"])
        self.assertEqual(empty["product"]["regret_max"], 0.)
        self.assertEqual(empty["product"]["missed_regret_max"], 0.)

    def test_replay_signature_is_stricter_than_numerical_tolerance(self):
        case = _case()
        rows = {arm: _row(case) for arm in ("cutset", "product", "routed")}
        signature = metrics.action_signature(case, rows)
        self.assertEqual(signature, ((0, (True, False, True), "lt_0.01"),) * 3)
        rows["product"][3] = 1.e-20  # Rounded exp is still 1.0.
        self.assertEqual(metrics.action_signature(case, rows)[1][0], 3)
        product = _score((case, *rows.values()))["all"]["product"]
        self.assertEqual(product["map_flips"], 1)
        self.assertEqual(product["regret_sum"], 0.)
        self.assertEqual(product["missed_flips"], 0)
        rows["product"][3] = 0.
        rows["cutset"][-4] = math.nextafter(.5, 0.)
        self.assertNotEqual(metrics.action_signature(case, rows), signature)

    def test_half_open_gap_bins(self):
        low, mid, high = "lt_0.01", "0.01_to_0.05", "ge_0.05"
        for boundary, below, at in ((.01, low, mid), (.05, mid, high)):
            self.assertEqual(metrics._gap_bin(math.nextafter(boundary, 0.)), below)
            self.assertEqual(metrics._gap_bin(boundary), at)
            self.assertEqual(metrics._gap_bin(math.nextafter(boundary, 1.)), at)

    def test_bad_trajectory_exterior_and_duplicate_case_rejected(self):
        case = _case(depth=2)
        row = _row(case)
        for bad in (row[:-1], row.reshape(4, 5), row.astype(np.float32)):
            with self.assertRaises(ValueError):
                _score((case, row, bad, row))
        for index, value in ((0, math.nan), (-1, math.inf), (-3, -.01), (-2, 1.0001)):
            bad = row.copy()
            bad[index] = value
            with self.assertRaises(ValueError):
                _score((case, row, row, bad))
        with self.assertRaises(ValueError):
            _score((case, row, row, row), (case, row, row, row))
        case["outer"][2] = math.nan
        with self.assertRaises(ValueError):
            _score((case, row, row, row))


if __name__ == "__main__":
    unittest.main()
