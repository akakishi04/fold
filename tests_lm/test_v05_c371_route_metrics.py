"""Invented log tables only. No experiment data or kernel calls."""
import json
import math
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_metrics as metrics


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
               for arm, row in zip(("cutset", "product", "routed", "dual"), rows, strict=True)}
    return metrics.score_cell(cell, primary)


class RouteMetricsTests(unittest.TestCase):
    def test_routed_flags_describe_final_output_while_reroutes_use_proposal(self):
        a, b = _case(), _case("b", 4, "triple")
        best = _row(a, 4, 1)
        close = _row(a, 1, 1.01, marginal=(.49, .25, .75))
        missed = _row(b, 1, 3, marginal=(.5, .26, .49))
        result = _score((a, best, close, best, best), (b, _row(b, 3, 1), missed, missed, _row(b, 3, 1)))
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
            (a, _row(a, 2, 2), _row(a, 1, 4, marginal=(.49, .5, .6)), _row(a, 2, 2), _row(a, 2, 2)),
            (b, _row(b, 1.2), _row(b, 2), _row(b, 1, 1.01, marginal=(.6, .3, .49)), _row(b, 1.2)),
            (c, _row(c, 4, 2), _row(c, 1, 1, 4), _row(c, 1, 4), _row(c, 4, 2)),
            (d, _row(d, 2), _row(d, 1.01, marginal=(.6, .5, .49)), _row(d, 2), _row(d, 2)))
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
        rows = [_row(case, 9), _row(case, 25), _row(case, 2), _row(case, 9)]
        for row, shift in zip(rows, (1000., -2000., 3000., 4000.), strict=True):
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
        rows = {arm: _row(case) for arm in ("cutset", "product", "routed", "dual")}
        signature = metrics.action_signature(case, rows)
        self.assertEqual(signature, ((0, (True, False, True), "lt_0.01", (True, False, False)),) * 4)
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
                _score((case, row, bad, row, row))
        for index, value in ((0, math.nan), (-1, math.inf), (-3, -.01), (-2, 1.0001)):
            bad = row.copy()
            bad[index] = value
            with self.assertRaises(ValueError):
                _score((case, row, row, row, bad))
        with self.assertRaises(ValueError):
            _score((case, row, row, row, row), (case, row, row, row, row))
        case["outer"][2] = math.nan
        with self.assertRaises(ValueError):
            _score((case, row, row, row, row))


    def test_all_four_trigger_combinations_use_product_once_per_case(self):
        a, b = _case(), _case("b", 2, "triple")
        c, d = _case("c", 4, "concentrated"), _case("d", 2)
        exact = [_row(case, 4, marginal=(.8, .25, .9)) for case in (a, b, c, d)]
        map_only = _row(a, 1, 1.01, marginal=(.8, .25, .9))
        bit_only = _row(b, 4, marginal=(.499, .501, .498))
        both = _row(c, 1, 1.01, marginal=(.499, .25, .9))
        neither = _row(d, 4, marginal=(.9, .25, .49))
        result = _score((a, exact[0], map_only, exact[0], exact[0]),
                        (b, exact[1], bit_only, bit_only, exact[1]),
                        (c, exact[2], both, exact[2], exact[2]),
                        (d, exact[3], neither, neither, neither))
        group = result["all"]
        self.assertEqual(group["reroutes"], 2)
        self.assertEqual(group["dual_reroutes"], 3)
        self.assertEqual(group["bit_only"], 1)
        self.assertEqual(group["both_flags"], 1)
        self.assertEqual(group["bit_fixed"], 1)
        self.assertEqual(group["dual_bit_fixed"], 1)
        self.assertEqual(group["dual_bit_introduced"], 0)
        self.assertEqual(group["dual"]["flagged"], 0)
        self.assertEqual(group["dual"]["bit_flips"], [0, 0, 1])
        self.assertEqual(group["dual"]["any_bit_flips"], 1)
        self.assertEqual(group["routed"]["bit_flips"], [1, 1, 2])
        self.assertEqual(group["routed"]["any_bit_flips"], 2)
        self.assertEqual(result["nonconcentrated"]["both_flags"], 0)
        self.assertEqual(result["nonconcentrated"]["dual_reroutes"], 2)
        for dimension in ("by_exact_gap", "by_depth", "by_template"):
            for name in ("dual_reroutes", "both_flags", "bit_only", "dual_bit_fixed",
                         "dual_bit_introduced"):
                self.assertEqual(sum(g[name] for g in result[dimension].values()), group[name])

    def test_bit_loss_uses_exact_margins_and_maximum_case_sum_including_ties(self):
        a, b, c = _case(), _case("b", 2), _case("c", 4, "triple")
        exact_a = _row(a, 4, marginal=(.8, .25, .9))
        exact_b = _row(b, 4, marginal=(.9, .25, .9))
        exact_c = _row(c, 4, marginal=(.5, .25, .9))
        fixed = _row(a, 4, marginal=(.499, .501, .499))
        missed = _row(b, 4, marginal=(.48, .25, .9))
        tie = _row(c, 4, marginal=(0., .25, .9))
        result = _score((a, exact_a, fixed, fixed, exact_a),
                        (b, exact_b, missed, missed, missed), (c, exact_c, tie, tie, tie))
        for arm in ("product", "routed"):
            summary = result["all"][arm]
            self.assertAlmostEqual(summary["bit_regret_max"], .6 + .5 + .8)
            self.assertAlmostEqual(summary["bit_regret_sum"], .6 + .5 + .8 + .8)
            self.assertEqual(summary["any_bit_flips"], 3)
        dual = result["all"]["dual"]
        self.assertAlmostEqual(dual["bit_regret_max"], .8)
        self.assertAlmostEqual(dual["bit_regret_sum"], .8)
        self.assertEqual(dual["any_bit_flips"], 2)
        self.assertEqual(result["by_depth"]["4"]["dual"]["bit_regret_sum"], 0.)
        empty = result["by_template"]["concentrated"]["dual"]
        self.assertEqual(empty["bit_regret_sum"], 0.)
        self.assertEqual(empty["bit_regret_max"], 0.)

    def test_binary_boundary_moves_signature_even_if_or_and_bit_choices_do_not_change(self):
        case = _case(depth=4)
        for edge in (.495, .505):
            inside = math.nextafter(edge, .5)
            outside = math.nextafter(edge, 1. if edge > .5 else 0.)
            row = _row(case, 5, marginal=(edge, inside, outside))
            rows = {arm: row.copy() for arm in ("cutset", "product", "routed", "dual")}
            signature = metrics.action_signature(case, rows)
            self.assertEqual(signature[3][3], (False, True, False))
            for i, arm in enumerate(rows):
                rows[arm][-4] = inside
                changed = metrics.action_signature(case, rows)
                self.assertEqual(changed[i][:3], signature[i][:3])
                self.assertEqual(changed[i][3], (True, True, False))
                rows[arm][-4] = edge
            for p, fires in ((edge, 0), (inside, 1), (outside, 0), (.5, 1)):
                proposal = _row(case, 5, marginal=(.25, .75, p))
                group = _score((case, row, proposal, proposal, proposal))["all"]
                self.assertEqual(group["bit_only"], fires)
                self.assertEqual(group["dual_reroutes"], fires)

    def test_report_inconsistent_dual_instead_of_inferring_zero_introductions(self):
        case = _case()
        exact = _row(case, 3, marginal=(.8, .2, .7))
        wrong = _row(case, 1, 3, marginal=(.1, .9, .2))
        group = _score((case, exact, exact, exact, wrong))["all"]
        self.assertEqual(group["dual_bit_introduced"], 1)
        self.assertEqual(group["dual_bit_fixed"], 0)
        self.assertEqual(group["dual"]["map_flips"], 1)
        self.assertEqual(group["dual"]["missed_flips"], 1)
        self.assertEqual(group["dual"]["bit_flips"], [1, 1, 1])
        self.assertAlmostEqual(group["dual"]["bit_regret_sum"], 1.6)

    def test_only_first_pass_trajectories_are_read_without_calling_a_solver(self):
        class FirstPass:
            def __init__(self, values):
                self.values = values

            def __getitem__(self, key):
                return self.values.pop(key)

        case = _case()
        first = _row(case, 5, marginal=(.25, .9, .75))
        first.setflags(write=False)
        source = FirstPass({("a", arm): first for arm in ("cutset", "product", "routed", "dual")})
        result = metrics.score_cell(dict(seed=123, n=12, family="invented", cases=[case]), source)
        self.assertEqual(source.values, {})
        self.assertEqual(result["all"]["dual_reroutes"], 0)
        self.assertEqual(result["all"]["dual"]["bit_regret_sum"], 0.)


if __name__ == "__main__":
    unittest.main()
