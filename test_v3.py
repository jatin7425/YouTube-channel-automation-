import unittest
import numpy as np

from subtitles import starts, VOCAB, clock
from soundtrack import accents


class Production(unittest.TestCase):
    def test_word_boundaries_and_repeated_letters(self):
        path = "_A_|_B_E_L_L_"
        scores = np.full((len(path),32), -40.)
        for i,c in enumerate(path):
            scores[i,VOCAB.index(c)] = 1
        self.assertEqual(starts(scores, "A|BELL"), [.02,.10])
        self.assertEqual(clock(59.998),"0:01:00.00")

    def test_too_short(self):
        with self.assertRaises(ValueError):
            starts(np.zeros((1,32)), "ALL")

    def test_accents(self):
        data = dict(media=["fire","fire","lightning","sunrise"],
                    delivery=["hook","action","danger","answer"])
        self.assertEqual(list(accents(data,[0,2,4,8])),
                         [("fire",0),("thunder",4),("bell",8)])
