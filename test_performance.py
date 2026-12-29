import base64
from datetime import date
import io
import json
import unittest
from unittest.mock import patch

from mythology import episode
from performance import CUES, cues, gemini


class Performance(unittest.TestCase):
    def test_full_rotation(self):
        for i in range(25):
            data = episode("rotate", date.fromordinal(730000+i))
            arc = cues(data)
            self.assertEqual(len(arc), len(data["lines"]))
            self.assertTrue(set(arc) <= CUES.keys())
            if "choices" in data:
                self.assertEqual(arc[3], "answer")
            self.assertGreater(len({CUES[c][0] for c in arc}), 2)

    @patch.dict("os.environ", GEMINI_TTS_KEY="fixture")
    @patch("performance.wave.open")
    @patch("performance.urllib.request.urlopen")
    def test_gemini_audio(self, post, wav):
        pcm = bytes(24000)
        audio = {"mimeType":"audio/L16;codec=pcm;rate=24000",
                 "data":base64.b64encode(pcm).decode()}
        body = {"candidates":[{"content":{"parts":[{"inlineData":audio}]}}]}
        post.return_value = io.StringIO(json.dumps(body))
        gemini(["A cave."], ["danger"])
        prompt = json.loads(post.call_args.args[0].data)["contents"][0]["parts"][0]["text"]
        self.assertIn(CUES["danger"][2], prompt)
        wav.return_value.__enter__.return_value.writeframes.assert_called_once_with(pcm)
