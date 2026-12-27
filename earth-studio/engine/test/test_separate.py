"""Testes reais do driver de overlap-add de separate.py — SEM o modelo
Demucs real (que não está disponível neste ambiente). Usa transformações
substitutas (stub) para verificar a reconstrução matemática.
"""
import sys
import os
import numpy as np
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from separate import overlap_add_separate  # noqa: E402


class TestOverlapAddSeparate(unittest.TestCase):
    def test_identity_transform_reconstructs_original_exactly(self):
        rng = np.random.default_rng(42)
        n = 20000
        audio = rng.uniform(-1, 1, size=(2, n)).astype('f')

        def identity(block):
            return block[None, :, :]  # 1 "fonte" = o próprio bloco

        out = overlap_add_separate(audio, identity, length=4096, stride=2048)
        np.testing.assert_allclose(out[0], audio, atol=1e-5)

    def test_multiple_sources_shapes_and_no_nan(self):
        n = 15000
        audio = np.ones((2, n), 'f') * 0.1

        def two_sources(block):
            return np.stack([block * 0.5, block * 0.5], axis=0)

        out = overlap_add_separate(audio, two_sources, length=4096, stride=2048)
        self.assertEqual(out.shape, (2, 2, n))
        self.assertTrue(np.isfinite(out).all())
        # As duas fontes somadas devem reconstruir o original (0.5 + 0.5 = 1x)
        np.testing.assert_allclose(out[0] + out[1], audio, atol=1e-5)

    def test_rejects_empty_audio(self):
        with self.assertRaises(ValueError):
            overlap_add_separate(np.zeros((2, 0), 'f'), lambda b: b[None], length=1024, stride=512)

    def test_rejects_audio_too_long(self):
        # Simula sem alocar 600s reais: usa MAX_SECONDS pequeno via monkeypatch indireto
        import separate
        n = separate.RATE * separate.MAX_SECONDS + 1
        huge = np.broadcast_to(np.zeros((2, 1), 'f'), (2, n))
        with self.assertRaises(ValueError):
            overlap_add_separate(huge, lambda b: b[None], length=1024, stride=512)

    def test_gap_in_coverage_raises_instead_of_silent_nan(self):
        # stride maior que length: deixa um trecho sem nenhum bloco cobrindo -> peso zero ali
        n = 10000
        audio = np.ones((2, n), 'f')
        with self.assertRaises(ValueError):
            overlap_add_separate(audio, lambda b: b[None], length=1024, stride=4096)

    def test_progress_callback_called_with_increasing_stop(self):
        n = 10000
        audio = np.zeros((2, n), 'f') + 0.01
        seen = []
        overlap_add_separate(audio, lambda b: b[None], length=4096, stride=2048, progress=lambda stop, total: seen.append(stop))
        self.assertTrue(len(seen) > 1)
        self.assertEqual(seen[-1], n)
        self.assertEqual(sorted(seen), seen)


if __name__ == '__main__':
    unittest.main()
