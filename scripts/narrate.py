"""Narrate each .txt in a folder to .mp3 with ElevenLabs. Skips files that already have audio."""
import json, os, pathlib, subprocess, sys, urllib.request

KEY = next((os.environ[k] for k in ("ELEVENLABS_API_KEY", "ELEVEN_LABS_API_KEY", "ELEVENLABS_KEY", "XI_API_KEY", "ELEVENLABS") if os.environ.get(k)), None)
if not KEY:
    sys.exit("No ElevenLabs key found in the repo secrets.")
VOICE = os.environ.get("VOICE_ID") or "nPczCjzI2devNBz1zQrb"  # Brian: deep, calm narrator
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)

def chunks(text, limit=3500):
    parts, cur = [], ""
    for para in text.split("\n\n"):
        if cur and len(cur) + len(para) > limit:
            parts.append(cur); cur = ""
        cur = (cur + "\n\n" + para) if cur else para
    if cur: parts.append(cur)
    return parts

def tts(text, prev, nxt):
    body = {"text": text, "model_id": "eleven_multilingual_v2", "previous_text": prev, "next_text": nxt,
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.15, "use_speaker_boost": True}}
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()

for f in sorted(src.glob("*.txt")):
    dest = out / (f.stem + ".mp3")
    if dest.exists():
        continue
    parts = chunks(f.read_text())
    pieces = []
    for i, p in enumerate(parts):
        piece = out / f"{f.stem}.part{i}.mp3"
        piece.write_bytes(tts(p, parts[i-1][-500:] if i else "", parts[i+1][:500] if i + 1 < len(parts) else ""))
        pieces.append(piece)
    lst = out / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in pieces))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", dest.name], cwd=out, check=True)
    for p in pieces: p.unlink()
    lst.unlink()
    print("made", dest)
