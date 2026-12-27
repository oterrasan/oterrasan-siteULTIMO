"""Testes reais de lyrics_plan.py, usando o cmudict instalado de verdade
(pacote de dados aberto via PyPI, sem custo), não um dicionário fake.
"""
import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lyrics_plan import split_syllables, plan_without_guide, pronunciations_by_word, PlanError  # noqa: E402

try:
    import cmudict
    LEXICON = cmudict.dict()
except ImportError:
    LEXICON = None


@unittest.skipUnless(LEXICON, 'cmudict não instalado')
class TestSplitSyllables(unittest.TestCase):
    def test_single_syllable_word(self):
        lines = split_syllables('love', LEXICON)
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(lines[0]), 1)
        self.assertEqual(lines[0][0][0], 'love')

    def test_multi_syllable_word_splits_with_continuation_prefix(self):
        lines = split_syllables('yesterday', LEXICON)
        syllables = lines[0]
        self.assertGreaterEqual(len(syllables), 2)
        self.assertEqual(syllables[0][0], 'yesterday')
        self.assertTrue(all(s[0].startswith('+yesterday') for s in syllables[1:]))

    def test_lines_split_on_punctuation(self):
        lines = split_syllables('hello there, my friend', LEXICON)
        self.assertEqual(len(lines), 2)

    def test_rejects_unknown_word(self):
        with self.assertRaises(PlanError):
            split_syllables('xyzzyqwerty', LEXICON)

    def test_rejects_empty_text(self):
        with self.assertRaises(PlanError):
            split_syllables('   ', LEXICON)

    def test_rejects_non_english_characters(self):
        with self.assertRaises(PlanError):
            split_syllables('love123', LEXICON)

    def test_rejects_too_many_syllables(self):
        long_text = ' '.join(['understanding'] * 10)  # muitas sílabas, estoura o limite de 32
        with self.assertRaises(PlanError):
            split_syllables(long_text, LEXICON)


@unittest.skipUnless(LEXICON, 'cmudict não instalado')
class TestPlanWithoutGuide(unittest.TestCase):
    def test_total_duration_respects_bpm_and_limit(self):
        lines = split_syllables('love you forever', LEXICON)
        score = plan_without_guide(lines, bpm=120, shift=0)
        total = sum(e[2] for e in score)
        self.assertLessEqual(total, 1000)
        self.assertGreater(total, 0)

    def test_rejects_when_total_exceeds_20_seconds(self):
        # BPM muito baixo alonga cada sílaba até estourar o limite de 1000 quadros (20s)
        lines = split_syllables('understanding every single moment of forever', LEXICON)
        with self.assertRaises(PlanError):
            plan_without_guide(lines, bpm=20, shift=0)

    def test_pronunciations_by_word_groups_syllables_under_base_word(self):
        lines = split_syllables('yesterday', LEXICON)
        pron = pronunciations_by_word(lines)
        self.assertIn('yesterday', pron)
        self.assertGreaterEqual(len(pron['yesterday']), 2)


if __name__ == '__main__':
    unittest.main()
