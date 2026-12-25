# tts2076 — Agent Instructions

Before generating, tuning, or editing any TTS voice lines in this repository, **always read the latest docs first**:
1. `README.md` — Authoritative Qwen3-TTS VoiceDesign & FFmpeg Wwise mastering learnings, cast split, and quickstart.
2. `voice_prompts.txt` — Locked character prompts, seeds, prefix/tail anchors, trim timestamps, and mastering filters for all 9 lines (`kiwi_001–002`, `lucy_001–004`, `rebecca_001–003`).
3. `generate_tts.py` — Reference offline generator implementing `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`, `atrim` anchor slicing, and two-pass linear `loudnorm` Wwise MP3 mastering.

## Non-Negotiable Rules
- **Offline text-prompted VoiceDesign only:** Use `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` (`bfloat16`, `attn_implementation="sdpa"`). Do not introduce cloud APIs, API keys, or external dependencies.
- **Speaker consistency & intonation:** Because `VoiceDesign` has no speaker embedding, use **in-context prefix anchoring** (prepend an approved line using the exact same `instruct` + `seed`, then slice with `trim_start_s`) to keep multi-line characters in the same voice, and append a trailing dummy sentence sliced with `trim_end_s` when short endings lift into upspeak.
- **Minimal transparent FFmpeg mastering:** Never use `rubberband` pitch/tempo stretching or heavy scooped EQ. Target **48,000 Hz, mono, 320 kbps CBR MP3** (`-b:a 320k -compression_level 0`, never `-q:a 0`), two-pass linear `loudnorm` (`I=-17:TP=-1.0:LRA=9`), and conservative silence trim (`-54 dB` start / `-56 dB` tail).
- **Mandatory ear-check & doc sync:** Always audition every newly generated clip by ear before locking it, remove temporary scratch files, and keep `README.md`, `voice_prompts.txt`, and `generate_tts.py` in sync whenever prompts, seeds, trim points, or learnings change.
- **Keep `README.md` concise and clean:** Never leak local machine paths or personal emails into tracked files or commits.
