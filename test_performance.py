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
        pcm = b"\x00\x10"*24000 + bytes(9600) + b"\x00\x10"*24000
        audio = {"type":"audio","data":base64.b64encode(pcm).decode()}
        body = {"steps":[{"type":"model_output","content":[audio]}]}
        post.return_value = io.StringIO(json.dumps(body))
        gemini(["A cave.","A star."], ["danger","wonder"])
        post.assert_called_once()
        items = json.loads(post.call_args.args[0].data)["input"][0]["content"]
        self.assertEqual(items[0]["annotations"][0]["style"],CUES["danger"][2])
        calls = wav.return_value.__enter__.return_value.writeframes.call_args_list
        self.assertEqual(len(calls),2)
        self.assertEqual(b"".join(c.args[0] for c in calls),pcm)

    @patch("performance.time.sleep")
    @patch("performance.urllib.request.urlopen")
    def test_retry(self, post, sleep):
        from urllib.error import HTTPError
        from performance import request_audio
        post.side_effect = [HTTPError("url",429,"quota",{},io.BytesIO(b"perMinute")),
                            io.StringIO("{}")]
        self.assertEqual(request_audio("url"),{})
        sleep.assert_called_once_with(10)
        post.side_effect = HTTPError("url",429,"quota",{},io.BytesIO(b"perDay"))
        with self.assertRaises(RuntimeError):
            request_audio("url")
        self.assertEqual(post.call_count,3)

    def test_no_speech(self):
        from performance import split_audio
        with self.assertRaises(ValueError):
            split_audio(bytes(96000),["First.","Second."])
