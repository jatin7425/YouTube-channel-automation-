"""Reserve each upload in a separate, fast-forward-only Git history."""
import datetime
import hashlib
import json
import os
import subprocess

import mythology

BRANCH = "shorts-history"


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def identity(data):
    if "format" in data:
        # Rewording, reshuffling answers or changing the voice is the same episode.
        return data["format"] + ":" + data["title"]
    if "game" in data:
        return data["game"] + ":" + fingerprint(data["rounds"])
    return "education:" + fingerprint(" ".join(data["lines"]).lower().split())


def next_episode(kind, day, topic, used, rewrite=None):
    pinned = topic and kind in ("story", "myth_quiz")
    candidates = []
    for offset in range(1 if pinned else 25):
        date = day + datetime.timedelta(days=offset)
        data = mythology.episode(kind, date, topic)
        if identity(data) not in used:
            # Prefer subjects that haven't already appeared in a story or quiz.
            subjects = set(data["media"]) & set(mythology.KEYS)
            seen = sum(bool(subjects.intersection(entry.get("subjects", []))) for entry in used.values())
            candidates.append((seen, date, data))
    if not candidates:
        raise SystemExit("No unused episode for this selection. Upload stopped. Choose another subject or expand the catalog.")
    _, date, data = min(candidates, key=lambda item: item[:2])
    if rewrite and data["format"] == "story":
        data = mythology.episode(kind, date, topic, rewrite)
    return data


def git(*args, body=None):
    return subprocess.run(["git", *args], input=body, text=True, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()


class Ledger:
    def __init__(self):
        git("fetch", "--no-tags", "origin", "refs/heads/"+BRANCH)
        self.head = git("rev-parse", "FETCH_HEAD")
        self.entries = json.loads(git("show", self.head+":history.json"))
        if not isinstance(self.entries, dict) or not self.entries:
            raise ValueError("Upload history unavailable")

    def save(self, message):
        blob = git("hash-object", "-w", "--stdin",
                   body=json.dumps(self.entries, indent=2, ensure_ascii=False)+"\n")
        tree = git("mktree", body=f"100644 blob {blob}\thistory.json\n")
        commit = git("-c", "user.name=github-actions[bot]", "-c",
                     "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                     "commit-tree", tree, "-p", self.head, "-m", message)
        # A concurrent writer makes this push fail before YouTube gets a request.
        git("push", "origin", commit+":refs/heads/"+BRANCH)
        self.head = commit

    def reserve(self, data, mode):
        key = identity(data)
        run = os.environ.get("GITHUB_RUN_ID")
        if key in self.entries or (run and any(run == e.get("run") for e in self.entries.values())):
            raise SystemExit("Duplicate episode or repeated workflow run. Upload stopped.")
        self.entries[key] = dict(status="pending", mode=mode, run=run,
                                 subjects=sorted(set(data.get("media", [])) & set(mythology.KEYS)),
                                 time=datetime.datetime.now(datetime.timezone.utc).isoformat())
        self.save("Reserve Short before upload")

    def complete(self, data, result):
        record = self.entries[identity(data)]
        visibility = result["status"]["privacyStatus"]
        record.update(status="uploaded", visibility=visibility)
        if visibility == "public":
            record["video"] = result["id"]
        self.save("Record YouTube upload receipt")
