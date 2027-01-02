# tts2076 (`2076-voices`) — Local TTS Workspace & Agent Instructions

Before generating, tuning, or editing any TTS voice lines in this workspace, **always read the latest docs in this repo first**:

1. `README.md` — Authoritative Qwen3-TTS VoiceDesign & FFmpeg Wwise mastering learnings, cast split (9 Qwen3-TTS Edgerunners lines + 15 vanilla CP2077 Ozob/V lines), and quickstart.
2. `voice_prompts.txt` — Locked character prompts, seeds, prefix/tail anchors, `atrim` timestamps, and mastering filters for all 9 lines (`kiwi_001–002`, `lucy_001–004`, `rebecca_001–003`).
3. `generate_tts.py` — Reference offline generator implementing `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`, `atrim` anchor slicing, and two-pass linear `loudnorm` Wwise MP3 mastering.

## Non-Negotiable Rules
- **Offline text-prompted VoiceDesign only:** Use `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` (`bfloat16`, `attn_implementation="sdpa"`). Do not introduce cloud APIs, API keys, or external dependencies.
- **Speaker consistency & intonation:** Because `VoiceDesign` has no speaker embedding, use **in-context prefix anchoring** (prepend an approved line using the exact same `instruct` + `seed`, then slice with `trim_start_s`) to keep multi-line characters in the same voice, and append a trailing dummy sentence sliced with `trim_end_s` when short endings lift into upspeak.
- **Minimal transparent FFmpeg mastering:** Never use `rubberband` pitch/tempo stretching or heavy scooped EQ. Target **48,000 Hz, mono, 320 kbps CBR MP3** (`-b:a 320k -compression_level 0`, never `-q:a 0`), two-pass linear `loudnorm` (`I=-17:TP=-1.0:LRA=9`), and conservative silence trim (`-54 dB` start / `-56 dB` tail).
- **Mandatory ear-check & doc sync:** Always audition every newly generated clip by ear before locking it, remove temporary `.\scratch\` files, and keep `README.md`, `voice_prompts.txt`, `generate_tts.py`, and `../cb2076/french-vanilla/manifest.txt` in sync whenever prompts, seeds, trim points, or learnings change.
- **Keep tracked files clean:** Never leak local machine paths, usernames, personal emails, secrets, or non-VoiceDesign tooling mentions into tracked files or commits.

## Local Toolchain (Self-Contained in This Directory)
- **Python / Qwen3-TTS venv:** `.\.venv-qwen\Scripts\python.exe`
- **Model caches (always set env vars):** `HF_HOME=<workspace>\models\hf`, `TORCH_HOME=<workspace>\models\torch`, `HF_HUB_DISABLE_SYMLINKS_WARNING=1`
- **Portable FFmpeg / FFprobe:** `.\tools\ffmpeg\ffmpeg.exe`, `.\tools\ffmpeg\ffprobe.exe`
- **Portable vgmstream:** `.\tools\vgmstream\vgmstream-cli.exe`
- **No global installs:** Keep all tools, caches, and virtualenvs inside this workspace; delete `.\scratch\` after auditioning.

## Multi-Agent Host Timeshare (`..\cp-devkit\tools\cp_lock.ps1`)
- **GPU TTS generation:** Wrap `generate_tts.py` runs with `..\cp-devkit\tools\cp_lock.ps1 run -LockProfile tts_gpu_gen -Worktree "." -AcquireTimeoutSeconds 600 -MaxRunSeconds 900` so GPU/VRAM usage coordinates cleanly across all sibling CP2077 workspaces (`cb2076`, `cb2078`, `cb2079`, `2076-chars`, `2076-voices`; see `../cp-devkit/docs/TIMESHARE_ARCHITECTURE.md`).
- Respect `HUMAN_PAUSE` (exit `20`) and Option 1 direct-launch unmanaged `Cyberpunk2077.exe` + 30s post-exit human cooldown (`human_activity.json`, exit `21`).

## Packing & Delivery
- Pack the Cyberpunk 2077 hybrid archive from `../cb2076` via:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\build_voice_pack.ps1 -VoiceDir french-vanilla -PackName FrenchVanilla -SubtitleMode FrenchVanilla -OutArchiveDir archive\pc\mod
  ```

## Runtime Coexistence & Pre-Commit Hygiene
- **Antigravity vs Kimi Coexistence:** See `../cp-devkit/AGENTS.md` and `../cp-devkit/.kimi/README.md`. Antigravity uses `~/.gemini/config` + `../cp-devkit/{skills,agents,rules}`; Kimi Code uses `~/.kimi-code` + `../cp-devkit/.kimi`. Use only the paths belonging to your current runtime and never modify the other runtime's config. In Kimi `/skill:pi` runs, each fresh `pi-author` self-tests atomic probes and self-checks contact sheets first via `Read`, while `pi-verify` runs the final sign-off gate.
- **Pre-Commit Hygiene Gate:** Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ..\cp-devkit\tools\check_repo_hygiene.ps1 -RepoRoot .` before committing or pushing (also enforced automatically on staged commits by the managed `.git/hooks/pre-commit` hook).
