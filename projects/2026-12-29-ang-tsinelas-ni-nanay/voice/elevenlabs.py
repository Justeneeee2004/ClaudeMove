"""ElevenLabs calls for this video's voice-over (copied from Ang Babae sa Pisong Pilak), with the key read from a .env file and sent only to ElevenLabs.

  python3 voice/elevenlabs.py status                       plan and credits left (no cost)
  python3 voice/elevenlabs.py voices [--language fil] [--search TEXT] [--gender male] [--age young]
                                                           search the shared voice library (no cost)
  python3 voice/elevenlabs.py mine                         the account's own voices (no cost)
  python3 voice/elevenlabs.py add PUBLIC_USER_ID VOICE_ID NAME
                                                           add a library voice to the account (no credits)
  python3 voice/elevenlabs.py tts --voice ID --text-file F --out OUT.mp3 [--model M] [--speed S]
                                                           speech with character timings (costs about one
                                                           credit a character on the multilingual models)

The key is ELEVENLABS_API_KEY in the workspace's .env (the folder that holds projects/). It is never
printed, logged or put in a URL or on a command line: it travels only in the xi-api-key header. Every tts call
writes OUT.mp3, OUT.alignment.json (the character timings) and OUT.request.json (what was sent, without the key).
"""
import argparse
import base64
import datetime
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
WORKTREE = os.path.dirname(os.path.dirname(PROJECT))
ENV_FILES = [os.path.join(WORKTREE, ".env")]
API = "https://api.elevenlabs.io"
VO = os.path.join(PROJECT, "assets", "audio", "vo")


def api_key():
    for path in ENV_FILES:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if line.startswith("export "):
                    line = line[7:].strip()
                if line.startswith("ELEVENLABS_API_KEY="):
                    value = line.split("=", 1)[1].strip().strip("'\"")
                    if value:
                        return value
    sys.exit("No ELEVENLABS_API_KEY value in " + " or ".join(ENV_FILES) + ".")


def call(method, path, params=None, body=None, timeout=120):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("xi-api-key", api_key())
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            call.cost = resp.headers.get("character-cost") or resp.headers.get("x-character-count")      # what the request was billed
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:600]
        sys.exit(f"ElevenLabs {method} {path}: HTTP {err.code}: {detail}")


def cmd_status(_):
    s = call("GET", "/v1/user/subscription")
    left = s.get("character_limit", 0) - s.get("character_count", 0)
    print(f"tier {s.get('tier')}, status {s.get('status')}, used {s.get('character_count')} of "
          f"{s.get('character_limit')} credits, {left} left, resets {s.get('next_character_count_reset_unix')}")


def cmd_voices(a):
    params = {"page_size": 50}
    for k in ("language", "search", "gender", "age", "accent", "locale"):
        if getattr(a, k):
            params[k] = getattr(a, k)
    r = call("GET", "/v1/shared-voices", params)
    os.makedirs(VO, exist_ok=True)
    tag = "_".join(f"{k}-{v}" for k, v in params.items() if k != "page_size") or "all"
    out = os.path.join(VO, f"shared_voices_{tag.replace(' ', '-')}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(r, fh, indent=1, ensure_ascii=False)
    for v in r.get("voices", []):
        langs = ",".join(sorted({x.get("language", "") for x in v.get("verified_languages", []) or []}))
        print(f"{v.get('voice_id')}  {v.get('public_owner_id')}  {v.get('name')!r}  {v.get('gender')}/{v.get('age')}  "
              f"accent={v.get('accent')}  lang={v.get('language')}  verified={langs}  {v.get('descriptive')}  "
              f"{v.get('use_case')}  free_ok={v.get('free_users_allowed')}  used={v.get('cloned_by_count')}")
    print(len(r.get("voices", [])), "voices; saved", out)


def cmd_mine(_):
    r = call("GET", "/v2/voices", {"page_size": 100})
    for v in r.get("voices", []):
        labels = v.get("labels") or {}
        print(f"{v.get('voice_id')}  {v.get('name')!r}  {v.get('category')}  {labels}")


def cmd_add(a):
    r = call("POST", f"/v1/voices/add/{a.public_user_id}/{a.voice_id}", body={"new_name": a.name})
    print("added as", r.get("voice_id"))


def cmd_tts(a):
    with open(a.text_file, encoding="utf-8") as fh:
        text = fh.read().strip()
    body = {"text": text, "model_id": a.model,
            "voice_settings": {"stability": a.stability, "similarity_boost": a.similarity, "style": a.style,
                               "use_speaker_boost": True, "speed": a.speed}}
    if a.model.startswith("eleven_v4"):         # v4 has no style or speed setting
        body["voice_settings"] = {"stability": a.stability, "similarity_boost": a.similarity}
        if a.clone_strength is not None:
            body["voice_settings"]["clone_strength"] = a.clone_strength
    if a.language:
        body["language_code"] = a.language
    if a.seed is not None:
        body["seed"] = a.seed
    r = call("POST", f"/v1/text-to-speech/{a.voice}/with-timestamps", {"output_format": "mp3_44100_128"}, body, timeout=600)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "wb") as fh:
        fh.write(base64.b64decode(r["audio_base64"]))
    stem = os.path.splitext(a.out)[0]
    with open(stem + ".alignment.json", "w", encoding="utf-8") as fh:
        json.dump({"alignment": r.get("alignment"), "normalized_alignment": r.get("normalized_alignment")}, fh,
                  ensure_ascii=False)
    with open(stem + ".request.json", "w", encoding="utf-8") as fh:
        json.dump({"voice_id": a.voice, "endpoint": "/v1/text-to-speech/{voice}/with-timestamps",
                   "output_format": "mp3_44100_128", "made": datetime.datetime.now().isoformat(timespec="seconds"),
                   **body}, fh, indent=1, ensure_ascii=False)
    ends = (r.get("alignment") or {}).get("character_end_times_seconds") or [0]
    print(f"wrote {a.out}: {len(text)} characters, {ends[-1]:.2f} s, billed {call.cost or 'unknown'}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    v = sub.add_parser("voices")
    for k in ("language", "search", "gender", "age", "accent", "locale"):
        v.add_argument("--" + k)
    sub.add_parser("mine")
    ad = sub.add_parser("add")
    ad.add_argument("public_user_id")
    ad.add_argument("voice_id")
    ad.add_argument("name")
    t = sub.add_parser("tts")
    t.add_argument("--voice", required=True)
    t.add_argument("--text-file", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--model", default="eleven_multilingual_v2")
    t.add_argument("--language", default=None, help="language_code to enforce, such as fil (eleven_v3 lists Filipino; multilingual_v2 does not take it)")
    t.add_argument("--clone-strength", type=float, default=None, help="eleven_v4 and professional clones only, 0 to 1 (ElevenLabs suggests 0)")
    t.add_argument("--stability", type=float, default=0.45)
    t.add_argument("--similarity", type=float, default=0.80)
    t.add_argument("--style", type=float, default=0.15)
    t.add_argument("--speed", type=float, default=1.0)
    t.add_argument("--seed", type=int, default=None, help="fixed seed, so candidates differ by voice and settings only")
    a = p.parse_args()
    {"status": cmd_status, "voices": cmd_voices, "mine": cmd_mine, "add": cmd_add, "tts": cmd_tts}[a.cmd](a)


if __name__ == "__main__":
    main()
