"""Synthetic unit tests for the optional audio probes. No benchmark labels."""
import unittest

import numpy as np

import audit_audio_only as audit


class TestAudioProbes(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(2026)

    def test_repeated_waveform(self):
        noise = self.rng.normal(size=14400)
        repeated = np.tile(noise, 8)
        original = self.rng.normal(size=len(repeated))
        result, stats = audit.foley([original, repeated, np.zeros_like(original)])
        self.assertEqual(result["clips"]["1"], "authentic")
        self.assertEqual(result["clips"]["2"], "foley_swapped")
        self.assertEqual(stats[1]["lag_ms"], 300)
        self.assertEqual(stats[2]["peak"], 0.0)

    def test_order(self):
        # Independent narrow-band noise bursts.
        clips = []
        for center in [1150, 550, 900]:
            freq = np.fft.rfft(self.rng.normal(size=audit.RATE))
            freq[np.abs(np.arange(len(freq)) - center) > 10] = 0
            clips.append(np.fft.irfft(freq))
        result, _ = audit.badminton(clips)
        self.assertEqual(result["ascending_order"], [2, 3, 1])

    def test_ring_strength(self):
        x = self.rng.normal(size=audit.RATE)
        x[100] = 100
        result, _ = audit.coins([x, 3*x, 2*x, .5*x])
        self.assertEqual([r["coin_id"] for r in result["coins"]
                          if r["verdict"] == "authentic"], [2, 3])

    def test_relative_bass(self):
        x = self.rng.normal(size=audit.RATE)
        y = x + .7 * np.roll(x, 1)
        result, _ = audit.tiles([x, y])
        self.assertEqual([r["condition"] for r in result["clips"]], ["solid", "hollow"])

    def test_input_checks(self):
        with self.assertRaises(ValueError):
            audit.spectrum(np.zeros(240))
        with self.assertRaises(ValueError):
            audit.run("geo-tile-hollow-001", np.zeros(audit.RATE))


if __name__ == "__main__":
    unittest.main()
