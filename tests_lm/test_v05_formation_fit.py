"""V5-B fitter checks using invented matrices only."""
import itertools
import json
import math
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import formation_fit as fitter


def _tables():
    rng = np.random.default_rng(52)
    design = rng.normal(size=(3, 8, 8, 9))
    target = design @ [0., .3, -.2, 0., .7, .1, 0., 0., .5] + rng.normal(0, .03, (3, 8, 8))
    p = rng.uniform(size=target.shape)**3
    p[0] = 0.
    p[0, 1, 4] = 1.
    return design, target, p / p.sum(axis=(1, 2), keepdims=True)


def _naive_loss(design, target, contexts, terms=(), weights=()):
    losses = []
    for x, y, p in zip(design, target, contexts, strict=True):
        errors = [float(y[i, j]) - math.fsum(x[i, j, k] * w for k, w in zip(terms, weights))
                  for i, j in np.ndindex(8, 8)]
        mean = math.fsum(q * e for q, e in zip(p.flat, errors))
        losses.append(math.fsum(e**2 / 64 + q * (e - mean)**2 for q, e in zip(p.flat, errors)))
    return math.fsum(losses) / len(losses) + 1e-9 * math.fsum(w*w for w in weights)


def _reference(design, target, contexts):
    # Independent rectangular least squares with one projection per sample.
    rows, labels = [], []
    for x, y, p in zip(design, target, contexts, strict=True):
        q = p.ravel()
        transform = np.vstack([np.eye(64) / 8, np.diag(np.sqrt(q)) @ (np.eye(64) - q)])
        rows.append(transform @ x.reshape(64, 9))
        labels.append(transform @ y.ravel())
    a = np.vstack(rows) / math.sqrt(len(rows))
    b = np.concatenate([*labels, np.zeros(5)]) / math.sqrt(len(rows))
    scores = {}
    for mask in itertools.combinations(range(9), 5):
        matrix = np.vstack((a[:, mask], math.sqrt(1e-9) * np.eye(5)))
        w = np.linalg.lstsq(matrix, b, rcond=None)[0]
        scores[mask] = (np.linalg.norm(matrix @ w - b)**2, w)
    return scores


class FormationFitTests(unittest.TestCase):
    def test_exhaustive_selection_matches_independent_least_squares_and_loss(self):
        data = _tables()
        for array in data:
            array.setflags(write=False)
        expected = _reference(*data)
        with patch.object(np.linalg, "solve", wraps=np.linalg.solve) as solve:
            result = fitter.fit(*data)
        self.assertEqual(solve.call_count, 126)
        self.assertEqual((result["tried"], result["rejected"]), (126, 0))
        self.assertEqual(fitter.FIXED, (0, 1, 3, 6, 7))
        self.assertAlmostEqual(result["base_objective"], _naive_loss(*data), places=13)
        best = min(expected, key=lambda key: expected[key][0])
        self.assertNotEqual(best, fitter.FIXED)
        for name, mask in (("fixed", fitter.FIXED), ("formed", best)):
            model = result[name]
            terms, weights = fitter.restore(model)
            self.assertEqual(terms, mask)
            np.testing.assert_allclose(weights, expected[mask][1], rtol=1e-12, atol=1e-13)
            self.assertAlmostEqual(model["objective"], expected[mask][0], places=13)
            self.assertAlmostEqual(model["objective"], _naive_loss(*data, terms, weights), places=13)

    def test_ties_zero_columns_and_per_sample_centering(self):
        x = np.zeros((2, 8, 8, 9))
        y = np.stack([np.full((8, 8), offset) for offset in (2., -3.)])
        result = fitter.fit(x, y, np.full_like(y, 1/64))
        self.assertEqual(result["formed"]["terms"], [0, 1, 2, 3, 4])
        self.assertEqual(result["formed"]["weights"], [0.] * 5)
        self.assertEqual(result["formed"]["objective"], 6.5)
        self.assertEqual(result["base_objective"], 6.5)

    def test_fixed_winner_has_independent_json_records_and_no_training_inputs(self):
        x, _, p = _tables()
        y = x[..., fitter.FIXED].sum(axis=-1)
        result = fitter.fit(x, y, p)
        self.assertEqual(set(result), {"formed", "fixed", "tried", "rejected", "base_objective"})
        self.assertEqual(result["formed"], result["fixed"])
        decoded = json.loads(json.dumps(result, allow_nan=False).encode("utf-8"))
        terms, weights = fitter.restore(decoded["fixed"])
        self.assertEqual(terms, fitter.FIXED)
        self.assertEqual(weights, tuple(result["fixed"]["weights"]))
        result["formed"]["weights"][0] = 0.
        self.assertEqual(result["fixed"], decoded["fixed"])
        self.assertEqual(fitter.fit(x, y, p), decoded)

    def test_excessive_weights_are_rejected_without_clipping_or_fallback(self):
        x = np.zeros((1, 8, 8, 9))
        x[..., 8] = 1.
        y = np.full((1, 8, 8), -9.)
        p = np.full_like(y, 1/64)
        result = fitter.fit(x, y, p)
        self.assertEqual(result["rejected"], math.comb(8, 4))
        self.assertEqual(result["formed"]["objective"], 81.)
        x[..., 8] = 0.
        x[..., 0] = 1.
        with self.assertRaisesRegex(ValueError, "fixed"):
            fitter.fit(x, y, p)

    def test_invalid_training_arrays(self):
        x, y, p = _tables()
        bad = [(x[:0], y[:0], p[:0]), (x[..., :8], y, p), (x, y[:, 0], p),
               (x, y, p[1:]), (x, y, p * np.array([1., .5, 1.5])[:, None, None])]
        negative = p.copy()
        negative[1, 0, :2] += [-.25, .25]
        bad.append((x, y, negative))
        for i, value in enumerate((x, y, p)):
            for invalid in (value.astype(np.float32), np.full_like(value, np.nan)):
                args = [x, y, p]
                args[i] = invalid
                bad.append(args)
        for i, args in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(ValueError):
                fitter.fit(*args)

    def test_model_schema_and_bounds(self):
        record = dict(terms=[0, 1, 2, 3, 8], weights=[-8., 8., 0., 0., 0.], objective=1.)
        self.assertEqual(fitter.restore(record), ((0, 1, 2, 3, 8), (-8., 8., 0., 0., 0.)))
        bad = [None, b"model", {}, dict(record, extra=0)]
        for key, values in (
            ("terms", [[0, 1], [0, 1, 3, 2, 8], [0, 1, 2, 2, 8], [0, 1, 2, 3, 9],
                       [0, True, 2, 3, 8], [-1, 1, 2, 3, 8], tuple(record["terms"])]),
            ("weights", [[0.] * 4, [True] * 5, [1] * 5, [8.01] * 5, [math.nan] * 5, [math.inf] * 5]),
            ("objective", [math.nan, math.inf, -1., True, 1, "1.0"]),
        ):
            bad.extend(dict(record, **{key: value}) for value in values)
        for model in bad:
            with self.subTest(record=model), self.assertRaises(ValueError):
                fitter.restore(model)
