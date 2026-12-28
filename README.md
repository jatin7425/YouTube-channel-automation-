# Daily Shorts

Enable GitHub Actions on the default branch.
Open **Actions → Daily Short → Run workflow** and select **demo** for a credential-free test.
Download the short artifact for the MP4 and transcript.

## Configure

LiteLLM is currently available locally only. The Actions workflow does not pass the proxy token. For a local preview set environment variables `MODE=preview`, `AI_PROVIDER=litellm`, and `LITELLM_KEY` (proxy token without the Bearer prefix) before running `python short.py`. Leave `AI_MODEL` blank for `gemini-3.5-flash` or select a chat pool from https://lite-llm-js.vercel.app/v1/models. Run preview first. Prompts and topics go to the proxy. Direct provider keys are unused in this mode.

### Direct providers

In Settings → Secrets and variables → Actions, add repository secret AI_KEY for
one provider. Set variable AI_PROVIDER to gemini (default), grok or openrouter.
Set AI_MODEL to a chat model ID currently available to your account if needed.
Set TOPICS to English subjects separated by |, e.g. baking bread|making pasta.
Run preview to generate a video without uploading. AI calls can cost money.

1. Create a YouTube channel. In Google Cloud enable YouTube Data API v3,
   configure OAuth consent and add the youtube.upload scope. Add your Google
   account as a test user if testing. Create a Desktop app OAuth client and
   download its JSON as client_secret.json beside authorize.py on your computer.
2. In a local Python environment run `python -m pip install google-auth-oauthlib`
   then `python authorize.py`. Choose the intended channel. Keep credentials
   private. Add installed.client_id and installed.client_secret from the JSON
   as repository secrets YT_CLIENT_ID and YT_CLIENT_SECRET. Save the contents of
   refresh_token.txt as YT_REFRESH_TOKEN. Remove local credential files securely.
3. Run private and check YouTube Studio. For unattended use, external OAuth apps
   in Testing generally lose refresh access after seven days. Move to Production
   and authorize again, completing Google's verification requirements as applicable.
   Separately, YouTube restricts uploads by newer unaudited API projects to private.
   See https://developers.google.com/youtube/v3/docs/videos/insert
4. For a general audience channel, set repository variable AUTO_PUBLISH to true
   to request public uploads daily at 14:17 UTC. Delete it to stop. Manual public
   uploads work independently. Change the cron in daily.yml to adjust timing.
   The script declares content as not made for kids. Review audience settings
   and synthetic content disclosure requirements before enabling publishing.

## Operations

Use Python 3.12, DejaVu Sans, espeak-ng, libsndfile and FFmpeg. Install dependencies with `python -m pip install -r requirements.in`.

The first run downloads Kokoro ONNX and voices (about 340 MB). Actions caches models. Set the VOICE variable to am_michael (default) or af_heart, for example. If Kokoro fails the whole script is narrated by Piper en_US-lessac-medium. If both fail the upload stops. Review voice licensing before commercial use.

Run python short.py for the offline demo in a clean working directory.
The renderer overwrites temporary media. The voice is English and synthetic.

Schedules can be delayed or missed. Enable GitHub Actions failure notifications.
Check Studio before repeating a failed upload. This starter skips scheduled reruns
but has no persistent history, fact checking, analytics or duplicate detection.
For long-term use, store published topics and video IDs in durable storage,
check pending uploads before retrying, use vetted sources and skip questionable
scripts. Monitor quota, billing, copyright claims and channel policy notices.
Repeated templated content may be ineligible for monetization.
