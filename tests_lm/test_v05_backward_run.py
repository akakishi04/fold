"""Small invented end-to-end controls and accounting for backward decisions."""
from collections import Counter
import unittest

from tools import backward_development as dev


class RunTests(unittest.TestCase):
    def test_balanced_execution(self):
        rows = [dev.order(i, rep) for rep in (0, 1) for i in range(dev.SAMPLE)]
        for col in zip(*rows, strict=True):
            self.assertEqual(set(Counter(col).values()), {6})
        pairs = Counter((x, y) for row in rows for x, y in zip(row, row[1:]))
        self.assertEqual(len(pairs), 20)
        self.assertEqual(set(pairs.values()), {6})

    def test_scoring_and_work(self):
        key = dict(seed=37, n=8, depth=4, template="triple", stage="DEV", wiring_id=0)
        wiring = dev.inputs._wiring("invented-run", 37, 8)
        cell = next(dev.inputs._paired(key, wiring, ("ring_chord",), dev.SAMPLE))
        data = dev.measure(cell)
        dev._counts([data])
        result = dev.report.summarize([data])
        for name in ("backward", "forward"):
            self.assertEqual((result[name]["map_flip"], result[name]["bit_flip"]), (0, 0))
        data["timings"][0]["steps"] = 0
        with self.assertRaises(ValueError):
            dev._counts([data])
