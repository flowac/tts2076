import argparse
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

KIWI_FILTER = "highpass=f=95,equalizer=f=1100:t=q:w=1.8:g=1.8,highshelf=f=3600:g=-5.5,lowpass=f=5500"
LUCY_FILTER = "highpass=f=85"
REBECCA_FILTER = "highpass=f=110,equalizer=f=300:t=q:w=1.1:g=-2.0,highshelf=f=3200:g=3.0"

# All 9 Edgerunners Qwen3-TTS VoiceDesign lines (Ozob & V use vanilla CP2077 audio)
SAMPLES = [
    {
        "id": "kiwi_001",
        "text": "Need a Plan B for a job coming up. Shard's got the drop details, gear for the prep.",
        "instruct": "A jaded, cold-hearted 40-year-old American woman speaking briskly and matter-of-factly in a low, dry, gravelly-smooth contralto—distant, indifferent, chilly emotional detachment, clinical and unimpressed, zero warmth or softness.",
        "filter": KIWI_FILTER,
        "seed": 1402,
    },
    {
        "id": "kiwi_002",
        "text": "Sure, room 102.",
        "instruct": "A jaded, cold-hearted 40-year-old American woman speaking briskly and matter-of-factly in a low, dry, gravelly-smooth contralto—chilly emotional detachment, unbothered deadpan bait, zero warmth.",
        "filter": KIWI_FILTER,
        "seed": 1502,
    },
    {
        "id": "lucy_001",
        "text": "Stay back. This has nothing to do with you.",
        "instruct": "An early-20s American woman speaking in a smooth, deeper low alto-leaning register—calm, slightly husky, soft close-mic breathiness with crisp s and t consonants—delivering a brisk, curt, guarded cold warning at a slightly quicker pace with only a very brief pause between sentences.",
        "filter": LUCY_FILTER,
        "seed": 911,
    },
    {
        "id": "lucy_002",
        "text": "Really? David's standing right there... Take his jacket off. You don't get to wear that.",
        "instruct": "An early-20s American woman speaking in a smooth, deeper low alto-leaning register—cool, guarded, crisp consonants—expressing curt unimpressed disbelief with understated cold irritation.",
        "filter": LUCY_FILTER,
        "seed": 1522,
        "trim_start_s": 2.95,
    },
    {
        "id": "lucy_003",
        "text": "Really? David's standing right there.",
        "instruct": "An early-20s American woman speaking in a smooth, deeper low alto-leaning register—cool, guarded, crisp consonants—expressing curt unimpressed disbelief with understated cold irritation.",
        "filter": LUCY_FILTER,
        "seed": 1522,
    },
    {
        "id": "lucy_004",
        "text": "Really? David's standing right there... Take his jacket off. You don't get to wear that... Don't. Just leave me alone, Vee... Stay back.",
        "instruct": "An early-20s American woman speaking in a smooth, deeper low alto-leaning register—cool, guarded, crisp consonants—expressing curt unimpressed disbelief with understated cold irritation.",
        "filter": LUCY_FILTER,
        "seed": 1522,
        "trim_start_s": 7.05,
        "trim_end_s": 9.50,
    },
    {
        "id": "rebecca_001",
        "text": "Hey! This salvage is ours, gonk! Back the fuck off!",
        "instruct": "An enraged, fierce 26-year-old American woman with a vibrant, sharp, clearly feminine adult mezzo-soprano voice shouting fast and loudly in raw territorial anger—cutting, crisp, bright clear articulation, full adult female intensity with zero male huskiness.",
        "filter": REBECCA_FILTER,
        "seed": 1541,
    },
    {
        "id": "rebecca_002",
        "text": "Who the hell are you? Wanna catch some led too?",
        "instruct": "An enraged, fierce 26-year-old American woman with a vibrant, sharp, clearly feminine adult mezzo-soprano voice shouting fast and loudly in raw furious confrontation—cutting, crisp, bright clear articulation, full adult female intensity with zero male huskiness.",
        "filter": REBECCA_FILTER,
        "seed": 1412,
    },
    {
        "id": "rebecca_003",
        "text": "Are you fucking kidding me?",
        "instruct": "A fiery, furious 26-year-old American woman with a sharp, bright, unmistakably feminine adult mezzo-soprano voice reacting with loud, sharp, disgusted disbelief and biting sarcasm—crisp clear projection.",
        "filter": REBECCA_FILTER,
        "seed": 1552,
    },
]


def resolve_tool(name: str, ffmpeg_dir: str) -> str:
    if ffmpeg_dir:
        cand = Path(ffmpeg_dir) / f"{name}.exe"
        if cand.exists():
            return str(cand)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"Missing {name}. Put it on PATH or pass --ffmpeg-dir.")


def master_to_wwise_mp3(in_wav: Path, out_mp3: Path, char_filter: str, ffmpeg: str, ffprobe: str, scratch: Path, trim_start_s: float = 0.0, trim_end_s: float | None = None) -> dict:
    pre_wav = scratch / f"pre_{out_mp3.stem}.wav"
    if trim_start_s > 0 and trim_end_s is not None:
        prefix_cut = f"atrim=start={trim_start_s}:end={trim_end_s},asetpts=PTS-STARTPTS,"
    elif trim_start_s > 0:
        prefix_cut = f"atrim=start={trim_start_s},asetpts=PTS-STARTPTS,"
    else:
        prefix_cut = ""
    trim = (
        f"{prefix_cut}{char_filter},aresample=48000,"
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-54dB:start_silence=0.05,"
        "areverse,"
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-56dB:start_silence=0.09,"
        "areverse"
    )
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(in_wav), "-ac", "1", "-ar", "48000", "-af", trim, "-c:a", "pcm_s24le", str(pre_wav)], check=True)
    null_sink = "NUL" if os.name == "nt" else "/dev/null"
    ln = subprocess.run([ffmpeg, "-hide_banner", "-i", str(pre_wav), "-af", "loudnorm=I=-17:TP=-1.0:LRA=9:print_format=json", "-f", "null", null_sink], capture_output=True, text=True, check=False)
    s = json.loads(re.search(r'\{[\s\S]*"input_i"[\s\S]*\}', ln.stderr).group(0))
    af = f"loudnorm=I=-17:TP=-1.0:LRA=9:measured_I={s['input_i']}:measured_TP={s['input_tp']}:measured_LRA={s['input_lra']}:measured_thresh={s['input_thresh']}:offset={s['target_offset']}:linear=true"
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(pre_wav), "-ac", "1", "-ar", "48000", "-af", af, "-c:a", "libmp3lame", "-b:a", "320k", "-compression_level", "0", str(out_mp3)], check=True)
    pre_wav.unlink(missing_ok=True)
    probe = json.loads(subprocess.check_output([ffprobe, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate,channels,bit_rate:format=duration", "-of", "json", str(out_mp3)], text=True))
    return {
        "file": out_mp3.name,
        "dur_s": round(float(probe["format"]["duration"]), 2),
        "hz": int(probe["streams"][0]["sample_rate"]),
        "ch": int(probe["streams"][0]["channels"]),
        "kbps": round(int(probe["streams"][0]["bit_rate"]) / 1000),
    }


def main():
    parser = argparse.ArgumentParser(description="Offline Qwen3-TTS VoiceDesign generator (Wwise MP3)")
    parser.add_argument("--out-dir", default="out_mp3")
    parser.add_argument("--ffmpeg-dir", default="")
    parser.add_argument("--only", nargs="*", default=[])
    args = parser.parse_args()

    ffmpeg = resolve_tool("ffmpeg", args.ffmpeg_dir)
    ffprobe = resolve_tool("ffprobe", args.ffmpeg_dir)
    out_dir = Path(args.out_dir)
    scratch = out_dir / ".scratch_tts"
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)

    jobs = [s for s in SAMPLES if not args.only or s["id"] in args.only]
    device = "cuda" if torch.cuda.is_available() else "cpu"
    t0 = time.time()
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map=device, dtype=torch.bfloat16, attn_implementation="sdpa")
    print(f"Loaded Qwen3-TTS-12Hz-1.7B-VoiceDesign on {device} in {time.time() - t0:.1f}s")

    try:
        for i, s in enumerate(jobs, 1):
            torch.manual_seed(s["seed"])
            if device == "cuda":
                torch.cuda.manual_seed_all(s["seed"])
            t1 = time.time()
            wavs, sr = model.generate_voice_design(text=s["text"], language="English", instruct=s["instruct"])
            raw = scratch / f"raw_{s['id']}.wav"
            sf.write(str(raw), wavs[0], sr)
            meta = master_to_wwise_mp3(raw, out_dir / f"{s['id']}.mp3", s["filter"], ffmpeg, ffprobe, scratch, s.get("trim_start_s", 0.0), s.get("trim_end_s"))
            raw.unlink(missing_ok=True)
            print(f"[{i}/{len(jobs)}] {meta['file']}: {meta['dur_s']}s | {meta['hz']}Hz | ch={meta['ch']} | {meta['kbps']}kbps (gen {time.time()-t1:.1f}s)")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    main()
