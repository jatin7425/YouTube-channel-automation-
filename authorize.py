"""Run on the computer where you sign in to Google."""
import argparse
import json
import os
from pathlib import Path
import subprocess

REPO = "github.com/jatin7425/YouTube-channel-automation-"


def persist(client, token):
    if not token:
        raise RuntimeError("Google did not return a refresh token")
    for name, value in (("YT_CLIENT_JSON", client), ("YT_REFRESH_TOKEN", token)):
        subprocess.run(["gh", "secret", "set", name, "--repo", REPO],
                       input=value, text=True, check=True)
        print("Saved", name, "to", REPO)


def main():
    from google_auth_oauthlib.flow import InstalledAppFlow

    parser = argparse.ArgumentParser()
    parser.add_argument("--github", action="store_true", help="Replace both upload secrets in " + REPO)
    parser.add_argument("--client", type=Path, default=Path("client_secret.json"))
    args = parser.parse_args()
    if args.github:
        subprocess.run(["gh", "secret", "list", "--repo", REPO],
                       stdout=subprocess.DEVNULL, check=True)
    raw = args.client.read_text()
    config = json.loads(raw)
    if "installed" not in config:
        parser.error("Use Google's Desktop app OAuth JSON")
    flow = InstalledAppFlow.from_client_config(config, ["https://www.googleapis.com/auth/youtube.upload"])
    credentials = flow.run_local_server(host="127.0.0.1", port=0, prompt="consent",
                                        access_type="offline", timeout_seconds=300)
    token = credentials.refresh_token
    if not token:
        raise RuntimeError("Google did not return a refresh token")
    if args.github:
        persist(raw, token)
    else:
        with os.fdopen(os.open("refresh_token.txt", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            f.write(token)
        print("Copy refresh_token.txt to the YT_REFRESH_TOKEN repository secret.")


if __name__ == "__main__":
    main()
