import unittest
from games import HOOKS, board, frame, generate_game


class Games(unittest.TestCase):
    def test_puzzles(self):
        for kind in HOOKS:
            for seed in range(100):
                data = generate_game(kind, seed)
                self.assertEqual(data, generate_game(kind, seed))
                self.assertEqual(len(data["rounds"]), 3)
                for level, item in enumerate(data["rounds"]):
                    if "choices" in item:
                        self.assertEqual(len(set(item["choices"])), 3)
                        answer = item["choices"][item["answer"]]
                        if kind == "math":
                            parts = item["question"].split()
                            a, b = int(parts[0]), int(parts[2])
                            value = a+b if level == 0 else a*b
                            if level == 2:
                                value -= int(parts[4])
                            self.assertEqual(int(answer), value)
                    elif kind == "reaction":
                        self.assertTrue(any(abs(84+abs((item["phase"]+f/30*item["speed"])%676-338)
                                                -item["target"]) <= item["radius"]-17
                                            for f in range((7-level)*30)))
                    elif kind == "scramble":
                        self.assertNotEqual(item["letters"], item["answer"])
                        self.assertCountEqual(item["letters"], item["answer"])
                    else:
                        self.assertIn(item["answer"], range(item["n"]**2))
                        if kind == "memory":
                            self.assertIn(item["answer"], item["lit"])

    def test_frames(self):
        for kind in HOOKS:
            for level, item in enumerate(generate_game(kind, "test")["rounds"]):
                for stage in ["play","answer"]:
                    img = frame(board(kind,level,item,stage),kind,item,stage,0,2)
                    self.assertEqual(img.size, (540,960))
