import datetime
import unittest
from unittest.mock import patch

import mythology as m
import short


class Mythology(unittest.TestCase):
    def test_rotation(self):
        titles = set()
        for day in range(730000,730025):
            date = datetime.date.fromordinal(day)
            data = m.episode("rotate",date)
            self.assertEqual(data,m.episode("mythology",date))
            self.assertEqual(len(data["media"]),len(data["lines"]))
            self.assertIn("commons.wikimedia.org",data["description"])
            self.assertIn("pexels.com",data["description"])
            self.assertTrue(set(data["media"]) <= m.MEDIA.keys())
            self.assertLess(len(data["title"]),91)
            if "choices" in data:
                self.assertEqual(data["choices"].count(data["correct"]),1)
                self.assertEqual(data["lines"][3],data["correct"]+".")
            titles.add(data["title"])
        self.assertEqual(len(titles),25)

    def test_subject(self):
        data = m.episode("story",datetime.date.today(),"Krishna")
        self.assertIn("Bhagavata",data["description"])
        self.assertEqual(data["tradition"],"Hindu")

    @patch("short.generate",return_value={"title":"Too few","lines":["missing"]})
    def test_reject_bad_ai_output(self, mocked):
        with self.assertRaises(ValueError):
            short.retell([], "Greek")
