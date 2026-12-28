"""Run on your own computer, never in Actions."""
from google_auth_oauthlib.flow import InstalledAppFlow
from pathlib import Path

flow = InstalledAppFlow.from_client_secrets_file(
    "client_secret.json", ["https://www.googleapis.com/auth/youtube.upload"])
credentials = flow.run_local_server(port=0, prompt="consent", access_type="offline")
if not credentials.refresh_token:
    raise RuntimeError("No refresh token received")
with Path("refresh_token.txt").open("x") as file:
    file.write(credentials.refresh_token)
    Path(file.name).chmod(0o600)
print("Copy refresh_token.txt to the YT_REFRESH_TOKEN repository secret.")
