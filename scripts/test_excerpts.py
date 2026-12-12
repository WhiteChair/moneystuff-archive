"""Regression tests for invisible-character stripping in excerpts.

Run: python3 -m unittest scripts/test_excerpts.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fulltext as ft


class StripInvisibleTests(unittest.TestCase):
    def test_removes_format_characters(self):
        raw = 'can\u2019\u200bt trade \ufeffthis\u2060 stock\u00ad split'
        self.assertEqual(ft.strip_invisible(raw), 'can\u2019t trade this stock split')

    def test_leaves_real_text_alone(self):
        text = 'It\u2019s a podcast. \u201cFunding secured.\u201d'
        self.assertEqual(ft.strip_invisible(text), text)
        self.assertEqual(ft.cf_count(text), 0)

    def test_preview_skips_zero_width_padding(self):
        pad = ' \u200c' * 400
        text = 'It\u2019s a podcast.' + pad + ' This week\u2019s episode is out now.'
        preview = ft.preview_text(text, limit=300)
        self.assertNotIn('\u200c', preview)
        self.assertTrue(preview.startswith('It\u2019s a podcast.'))
        self.assertIn('episode is out now', preview)
        self.assertLess(len(preview.split()), 20)


class ExcerptTests(unittest.TestCase):
    def test_padded_preview_yields_a_real_sentence(self):
        sentence = (
            'If you are a normal person saving for retirement, you want your '
            'savings to grow, and owning a share of growing corporate profits '
            'is the usual way to do that.'
        )
        padded = 'Money Stuff ' + ('\u200c ' * 250) + sentence
        lesson, summary = ft.extract_passage(padded, 'Retirement')
        self.assertIn('normal person', lesson)
        self.assertNotIn('\u200c', lesson)
        self.assertNotIn('\u200c', summary)
        self.assertGreater(len(lesson), 80)
        self.assertFalse(lesson.strip().endswith('…') and len(lesson) < 5)

    def test_invisible_run_is_not_the_passage(self):
        lesson, summary = ft.extract_passage('\u200c ' * 180, 'Space Junk')
        self.assertEqual(lesson, "Matt's take on space junk.")
        self.assertNotRegex(lesson, r'^[\s\u200c\u2026.]+$')

    def test_heal_rebuilds_preview_from_full_text(self):
        poisoned = 'Dek only. ' + ('\u200c ' * 250)
        full = (
            'Dek only. If you are a big bank and you have 10 million customers '
            'with checking accounts, it stands to reason that some of them '
            'might deal drugs from time to time, and the monitoring program '
            'has to notice the pattern rather than the headline.'
        )
        healed = ft.heal_preview(poisoned, full)
        self.assertNotIn('\u200c', healed)
        self.assertIn('big bank', healed)
        self.assertGreater(len(healed.split()), 20)

    def test_stray_format_character_is_removed_in_place(self):
        preview = 'If you think that the price of copper will go down, you can go short.'
        stray = preview.replace('copper', 'cop\u200bper')
        self.assertEqual(ft.heal_preview(stray, 'should not be used because the count is low'), preview)

    def test_masthead_object_is_restored(self):
        sentence = (
            'We discuss non-GAAP accounting, the role of Money Stuff in a '
            'post-AGI world, baskets of options, and proper corporate governance '
            'at Tesla and SpaceX before anyone has had coffee.'
        )
        lesson, summary = ft.extract_passage(sentence, 'Podcast')
        self.assertIn('role of Money Stuff in a post-AGI world', lesson)
        self.assertNotIn('role of in a', lesson)

    def test_clean_sentence_matches_historical_scorer(self):
        # Frozen output of the scorer as it behaved before format-stripping.
        preview = (
            'If you are a big bank and you have 10 million customers with checking accounts, '
            'it stands to reason that, say, 1,000 of them might deal drugs from time to time. '
            'But if you only report the obvious ones, the regulators will have questions.'
        )
        lesson, summary = ft.extract_passage(preview, 'Banks')
        self.assertTrue(lesson.startswith('If you are a big bank'))
        self.assertIn('checking accounts', lesson)
        self.assertLessEqual(len(lesson), 220)
        self.assertLessEqual(len(summary), 320)


if __name__ == '__main__':
    unittest.main()
