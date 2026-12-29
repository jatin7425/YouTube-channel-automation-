# Daily Shorts

Enable GitHub Actions on the default branch.
Open **Actions → Daily Short → Run workflow** and select **demo** for a credential-free test.
Download the short artifact for the MP4 and transcript.

## World Legends

The default `rotate`, `mythology` and `mythology_rotate` scan the catalog from today's UTC slot. Each upload skips reserved and uploaded titles, preferring less-used subjects. The catalog contains ten stories, ten quizzes and five comparisons. Story and quiz are separate formats. Previously uploaded subjects can appear in another format.

### Upload history

The workflow needs GitHub Actions **Contents: write** on the repository to update `history.json` on the separate `shorts-history` branch. No new secrets are required. Keep that branch intact. This history covers tracked uploads from this repository, not unrelated YouTube uploads. It was seeded with five public receipts from Dec 28–29, 2026.

- A private or public run reserves the episode before sending video bytes and records the receipt after acceptance. A failed reservation or missing history stops the upload. Private uploads also count, so publish a private test from Studio if you want it public.
- Demo and preview never write history. Use demo to replay an explicit topic. An already-used pinned topic or exhausted catalog stops the upload. Add new episodes to expand the selection. A rewrite or different voice does not reset it.
- If a run dies after reserving, check Studio before clearing a pending record. Only remove the matching entry on shorts-history if you confirmed no video exists. Existing uploads are never deleted.
- Start a new workflow run for the next episode. Avoid rerunning old commits, which can still use the original workflow without history.

For a first preview choose **story → Amaterasu → demo**. The topic dropdown applies to story and myth_quiz. Use **private** to test a YouTube upload. Manual **public** uploads immediately.

| CONTENT | Scheduled format |
|---|---|
| rotate | World mythology mix |
| story | Standalone narrated legend |
| myth_quiz | Multiple choice, four seconds to guess and a narrated explanation |
| compare | Two traditions with a shared theme |
| games | Original nine-game rotation |

No new secrets are needed for these formats. Leave `MYTH_AI` unset for original scripts in legends.py. Set it to `true` with an AI provider below for optional story rewrites in preview and upload modes. Check accuracy before enabling scheduled rewrites. It does not generate new topics. Use the script and source references in the artifact for review.

Footage uses a reviewed manifest of [Pexels stock clips](https://www.pexels.com/license/) and historical artwork on Wikimedia Commons. Each source URL and file checksum is in media.json. The upload description includes references and source links. Downloads are cached. A missing or changed file stops the run. Review the source and rights before replacing a URL and checksum. All stock audio is discarded.

## Channel setup

1. Use **demo** with a content selection. Games use local synthetic voices and generated artwork. No API keys, external footage, database or paid AI subscription needed. The first run downloads the voice model.
2. Follow **YouTube authorization** below and add the two repository secrets. Run **private** once and check the result in YouTube Studio.
3. Set Actions variable `AUTO_PUBLISH=true` to enable daily public uploads at 14:17 UTC (19:47 IST). Remove it to pause. Manual public runs upload immediately regardless of this variable.
4. The optional repository variable `CONTENT` defaults to `rotate`. This selects World Legends by UTC date. Set it to one game to pin the format. Manual runs use the content dropdown instead. Optional `VOICE` defaults to `am_michael`.

| CONTENT | Viewer challenge |
|---|---|
| emoji | Find the one different face |
| math | Solve arithmetic |
| trivia | Answer general knowledge questions |
| memory | Spot a missing light |
| reaction | Pause with the ball inside the target |
| difference | Compare two grids |
| scramble | Unscramble a word using a hint |
| sequence | Complete a number pattern |
| code | Predict Python output |
| education | Generate an educational script with an AI provider |

Each game has three self-scored rounds. YouTube cannot record player input inside the MP4. The date determines the puzzles. Repeating a format on the same day repeats the video. Trivia and word banks are finite. Expand them in games.py for longer campaigns. Review the audience setting and originality before monetizing.

Local demo on Linux after installing dependencies below: `CONTENT=memory MODE=demo python short.py`. Run `python -m unittest` for offline checks.

## Optional AI configuration for education and story rewrites

LiteLLM is currently available locally only. The Actions workflow does not pass the proxy token. For a local preview set environment variables `MODE=preview`, `AI_PROVIDER=litellm`, and `LITELLM_KEY` (proxy token without the Bearer prefix) before running `python short.py`. Leave `AI_MODEL` blank for `gemini-3.5-flash` or select a chat pool from https://lite-llm-js.vercel.app/v1/models. Run preview first. Prompts and topics go to the proxy. Direct provider keys are unused in this mode.

### Direct providers

In Settings → Secrets and variables → Actions, add repository secret AI_KEY for
one provider. Set variable AI_PROVIDER to gemini (default), grok or openrouter.
Set AI_MODEL to a chat model ID currently available to your account if needed.
Set TOPICS to English subjects separated by |, e.g. baking bread|making pasta.
Run preview to generate a video without uploading. AI calls can cost money.

## YouTube authorization

1. Create a YouTube channel. In Google Cloud enable YouTube Data API v3,
   configure OAuth consent and add the youtube.upload scope. Add your Google
   account as a test user if testing. Create a Desktop app OAuth client and
   download its JSON as client_secret.json beside authorize.py on your computer.
2. Install GitHub CLI, run `gh auth login` and install `python -m pip install google-auth-oauthlib`.
   Run `python authorize.py --github` locally. Select the intended channel and approve uploads.
   This replaces YT_CLIENT_JSON and YT_REFRESH_TOKEN in jatin7425/YouTube-channel-automation-
   via standard input without writing the token to disk. The two updates are sequential.
   If interrupted, rerun before uploading. Use `--client PATH` for a different JSON path.
   Each upload exchanges the stored refresh token for a fresh access token. Reauthorize
   if Google revokes or expires the grant. Without --github the script writes refresh_token.txt
   for manual setup instead. Keep all credentials private.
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
Check Studio before repeating a failed upload. Monitor quota, billing, copyright claims and channel policy notices.
Repeated templated content may be ineligible for monetization.

## World Legends narration

The default Kokoro voice changes tempo and pause length by scene. The final mix targets −16 LUFS with a −1.8 dBTP ceiling. Piper is the offline backup once models are cached. No extra account is required.

For acting directions, add a Google AI Studio key as the Actions secret `GEMINI_TTS_KEY` and set variable `TTS_ENGINE=gemini`. Optional variables `TTS_VOICE` (default `Charon`) and `TTS_MODEL` (default `gemini-3.8-flash-lite-tts`, also used for the old 2.5 default) select a supported Google speech voice and model. This sends one request per video including demos, with up to two retries for transient failures, subject to Google's charges and quotas. Preview before publishing. To disable it, unset TTS_ENGINE.

If a speech request fails the entire narration switches to Kokoro, then Piper. Check `narrator` and `delivery` in script.json to verify the actual result. These settings are independent of MYTH_AI and do not change game or education narration.

Gemini uses the Interactions API with per-scene style directions. Scene captions follow quiet gaps estimated from audio energy and script lengths. These are approximate sentence boundaries. Failed alignment triggers a complete local re-render. Rate-limit diagnostics omit raw responses and credentials.

## V3 audio and dynamic captions

World Legends stories, comparisons and mythology quizzes include a bundled original instrumental score and four sound effects created with Sound. The score fades and ducks under the voice. Scene accents play at most once per effect. The workflow uses these files locally and needs no music account.

Spoken English captions use the [quantized Wav2Vec2 model](https://huggingface.co/Xenova/wav2vec2-base-960h) to align the script to each recording on CPU. The first download is cached with the narrator models. The active word turns gold. The three interactive quiz screens keep the question and choices visible. If alignment fails, subtitles use estimated timing. Check the captions, effects and narrator fields of script.json after a demo. Pronunciations and scene boundaries may affect accuracy.

Use **demo** explicitly to preview without uploading. Local rendering requires FFmpeg with libass enabled.
