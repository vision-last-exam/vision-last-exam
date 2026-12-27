"""Synthetic tests for the opt-in tile control. No media or verifier required."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import audit_audio_only as audit


TASK = "geo-tile-hollow-001"


class TestTileGain(unittest.TestCase):
    def test_common_gain_and_no_mutation(self):
        x = np.array([.25, -.75, 0., .5])
        original = x.copy()
        ref, peak = audit.normalize_peak(x)
        self.assertEqual(peak, .75)
        self.assertEqual(ref[1], -1.)
        for db in (0, -3, -6, -12, 6):
            scaled, _ = audit.normalize_peak(x * 10**(db / 20))
            np.testing.assert_allclose(ref, scaled, rtol=1e-14)
        np.testing.assert_array_equal(x, original)

    def test_invalid_stream(self):
        for values in ([], [0., 0.], [np.nan, 1.], [np.inf], [-np.inf]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                audit.normalize_peak(np.asarray(values))

    def test_strict_duty_and_odd_groups(self):
        def burst(n):
            x = np.zeros((280, 240))
            x[:n] = .04
            return x.ravel()

        x, y = burst(27), burst(28)
        ans, rows = audit.tiles([x, y])
        self.assertEqual([r["group"] for r in rows], [0, 1])
        self.assertEqual(rows[1]["duty"], .1)
        self.assertEqual([r["condition"] for r in ans["clips"]], ["solid"] * 2)
        _, attenuated = audit.tiles([y / 2])
        self.assertEqual(attenuated[0]["duty"], 0.)

    def test_control_does_not_cancel_local_gain_or_clipping(self):
        x = np.array([1., .5, .25, -.5])
        for y in (x * [1., 1., .5, .5], np.clip(2*x, -1., 1.)):
            self.assertFalse(np.allclose(audit.normalize_peak(y)[0], x))

    def test_cli_default_and_whole_stream_control(self):
        # The largest absolute sample is in the lead-in, outside every window.
        x = np.full(23 * audit.RATE, .02)
        x[0] = -.5
        with tempfile.TemporaryDirectory() as temp:
            for flag in ([], ["--normalize-peak"]):
                out = Path(temp) / ("peak" if flag else "raw")
                argv = ["probe", TASK, "--align-pts", "--rotate", "2",
                        "--output", str(out)] + flag
                with patch.object(sys, "argv", argv), \
                        patch.object(audit, "read_audio", return_value=x) as read, \
                        patch.object(audit, "run", wraps=audit.run) as run:
                    audit.main()
                    self.assertTrue(read.call_args[0][1])
                    task, actual, rotate = run.call_args[0]
                    self.assertEqual((task, rotate), (TASK, 2))
                    np.testing.assert_array_equal(actual, x / .5 if flag else x)
                info = json.loads((out / "audio_probe.json").read_text())
                answer = json.loads((out / "answer.json").read_text())
                expected, rows = audit.run(TASK, x / .5 if flag else x, 2)
                self.assertEqual(answer, expected)
                meta = dict(task=TASK, align_pts=True, rotate=2, measurements=rows)
                if flag:
                    meta.update(normalization="stream_peak", input_peak=.5)
                self.assertEqual(info, meta)

    def test_reject_other_tasks_before_decoding(self):
        argv = ["probe", "forensics-coin-ping-001", "--normalize-peak", "--output", "unused"]
        with patch.object(sys, "argv", argv), patch("sys.stderr"), \
                patch.object(audit, "read_audio") as read, self.assertRaises(SystemExit) as exc:
            audit.main()
        self.assertEqual(exc.exception.code, 2)
        read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
