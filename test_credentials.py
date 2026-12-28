import unittest
from unittest.mock import patch
from short import env, youtube_credentials


class Credentials(unittest.TestCase):
    @patch.dict(env, YT_REFRESH_TOKEN="test", YT_CLIENT_ID="old",
                YT_CLIENT_SECRET="secret", clear=True)
    def test_json_precedence_and_legacy(self):
        env["YT_CLIENT_JSON"] = ""
        self.assertEqual(youtube_credentials()["client_id"], "old")
        env["YT_CLIENT_JSON"] = '{"installed":{"client_id":"new","client_secret":"value"}}'
        self.assertEqual(youtube_credentials(), dict(client_id="new", client_secret="value",
                                                   refresh_token="test"))
        del env["YT_REFRESH_TOKEN"]
        with self.assertRaisesRegex(ValueError, "YT_REFRESH_TOKEN"):
            youtube_credentials()

    @patch.dict(env, YT_REFRESH_TOKEN="test", clear=True)
    def test_invalid_json(self):
        for raw in ["broken", '{"web":{}}', '{"installed":{}}']:
            env["YT_CLIENT_JSON"] = raw
            with self.assertRaisesRegex(ValueError, "YT_CLIENT_JSON"):
                youtube_credentials()


class Persistence(unittest.TestCase):
    @patch("authorize.subprocess.run")
    def test_secret_storage(self, run):
        from authorize import persist, REPO
        with self.assertRaises(RuntimeError):
            persist("client-data", None)
        run.assert_not_called()
        persist("client-data", "token-data")
        self.assertEqual(run.call_count, 2)
        for call, name, value in zip(run.call_args_list,
                                     ["YT_CLIENT_JSON", "YT_REFRESH_TOKEN"],
                                     ["client-data", "token-data"]):
            self.assertEqual(call.args[0], ["gh", "secret", "set", name, "--repo", REPO])
            self.assertEqual(call.kwargs, dict(input=value, text=True, check=True))
