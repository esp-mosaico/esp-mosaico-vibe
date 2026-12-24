# Sound effects and vibration feedback

Learned on signal_lab 0.3.0 (2026-09-22): ten motor patterns plus 18 recorded sound cues, host-tested,
flashed and pushed. Use it when a port asks for "音效", "震动反馈", "换成真实录音" or a specific
franchise sound.

## Sourcing sounds: licence first, and the user approves each download

- **Do not fetch franchise audio** (an anime character's voice or theme, a game's jingle) even when the user
  names it ("要《七龙珠》里面神龙的配音"). The rights holder owns it, the files online are rips on
  untrusted hosts, and the firmware plus a pushed repo would redistribute it. Say so once, then offer:
  (a) the user supplies a clip they hold the rights to → bake it through a git-ignored local override
  (below); (b) CC0 / royalty-free recordings that evoke it (roar + thunder, fanfare).
- "音效你不要合成，直接去下载" means recorded, not generated. Kenney.nl packs are CC0 1.0 (commercial use,
  no attribution needed) and serve direct zips: Interface Sounds (100 clips, 0.8 MB), Sci-fi Sounds
  (70, 5.9 MB), Music Jingles (85, 1.2 MB). Get the size with `curl -sIL <zip> | grep -i content-length`
  (no download), list filename/source/licence/size, and download only after an explicit yes.
- Zips unpack into `Audio/` subfolders (Music Jingles one level deeper, e.g. `Audio/8-bit jingles/`).
  Find files with a recursive glob, not by the flat names in a listing.
- Keep the chosen source files **and each pack's `License.txt`** in the repo (`assets/sfx/`, a few
  hundred KB), note the source in `NOTICE.md`, and bake from them — the pack is reproducible from a clone.

## Baking recordings for the device

- ffmpeg from Homebrew can be broken (2026-09-22: `libx265.216.dylib` missing, every call dies in dyld,
  and a `2>/dev/null` hides it as "no output"). `soundfile` (libsndfile 1.2 reads Ogg Vorbis) plus
  `scipy.signal.resample_poly` in Homebrew `python3` do the job; `afconvert` converts MP3 → WAV.
- Per cue: mix to mono, resample to the pack's rate (48 kHz), trim to the on-screen stage length with a
  ~120 ms fade, normalise to a per-cue peak (clicks −9 dBFS, fanfares −2), encode. A pitch step for a
  counter ("ball n") is a resample from `rate * 2**(semitones/12)` — still the recording, not synthesis.
- Reuse the project's encoder and pack writer instead of a second format: signal_lab split
  `write_pack()` out of `tools/bake_audio.py` (and moved its Playwright import into `main()` so the module
  imports without a browser); `tools/bake_recorded_audio.py` holds the cue table
  `(cue, name, file, peak_db, max_s, semitones)` and records recording/licence per clip in
  `audio_manifest.json`.
- A developer-owned clip: `--clip CUE=FILE`, files in `assets/sfx/local/` (git-ignored), manifest says
  "supplied by the developer". The default bake must stay byte-identical when no override is given.
- **Measure the codec, don't assume it.** Decode the baked ADPCM back and compute SNR against the
  pre-encode PCM. 4-bit IMA ADPCM held 19–60 dB on most clips, but 10–20 ms clicks got 7–9 dB (the step
  size cannot adapt to a transient that short) and a square-wave chiptune 15 dB. Write the decoded clips
  as WAV previews so the user can `afplay` exactly what the board will play before a flash.
- A pack header limit is part of the contract: signal_lab's loader accepts ≤ 32 clips, ≤ 10 s each, and a
  CRC per clip; a new cue id (20 = "set complete") needs no loader change, only an emitter.

## Vibration on the Mosaico board

- Use the vibe BSP, not a hand-built driver: `bsp_motor_init()`, `bsp_motor_set_strength(0..100)`
  (`bsp/motor.h`; GPIO 8, LEDC low-speed timer 0 / channel 0, 5 kHz, 10-bit, `CONFIG_BSP_MOTOR_ENABLE_PWM`).
  Check nothing else in the project uses LEDC timer 0 or GPIO 8.
- Shape: the portable core emits a request (`REQ_HAPTIC`, argument = pattern id) exactly like a sound
  cue; the device platform forwards it to a motor task. Patterns are `(strength %, ms)` steps. An ERM
  motor needs ~20 ms to spin up, so no pulse shorter than that; FreeRTOS here ticks at 100 Hz.
- A **one-slot queue with `xQueueOverwrite`**, and waiting on that queue between steps instead of
  `vTaskDelay`, lets a new pattern cut the current one — rapid taps never pile up into a long buzz.
- The task only touches LEDC registers, so its stack can go to PSRAM (`xTaskCreateWithCaps(...,
  MALLOC_CAP_SPIRAM)`, 2.5 KB) and cost no internal SRAM. A task created with caps must not
  `vTaskDelete(NULL)` itself — on a failed init, log once and park it with `vTaskSuspend(NULL)`.
- Give vibration its own switch, independent of mute, and have switching it on answer with a pulse.
  Emit a generic tick for every accepted tap first, then let the action's own pattern replace it; a
  disabled control gets a distinct "no" pattern next to its explanatory toast.

## Host side and tests

- Every platform backend must accept the new request kind: signal_lab's PC `request()` answers unknown
  kinds with `EV_JOB_END` status −1, which would turn every tap into a job error. Ignore it explicitly.
- Count requests in the host API (`haptics`, `last_haptic`, `last_audio` — sound cues only, not stop
  `0` or volume `1000+v`) so tests can assert "the seventh ball plays cue 20 and the completion pattern".
- The app starts muted: a sound assertion needs the scenario unmuted first, and that changes the speaker
  icon in that scenario's reference screenshots. Diff the screenshots (`ImageChops.difference().getbbox()`)
  and confirm the only change is the icon before committing them.
- Timed stages are edge-triggered: a test that jumps from 5.2 s to 8.6 s skips a stage that starts at
  8.2 s and ends at 8.6 s — its cue never fires. Step through each stage, or assert "≥ n events and the
  last one is one of the final two".
- New UI text (the switch label) means regenerating the font subset and glyph warm list; restrict the
  subsetter's source scan to the app's own directories — a recursive `*.c` scan reached
  `managed_components/espressif__freetype/builds/amiga/…/ftsystem.c`, which is not UTF-8, and crashed.

## Opus instead of ADPCM (Cloudling, 2026-09-22)

- When the user asks for Opus: encode on the host with Homebrew's **libopus** from a tiny C tool (`opus_encoder_create`
  48 kHz mono, `OPUS_APPLICATION_AUDIO`, complexity 10, 20 ms frames, raw packets as `[u16 len][packet]`), and decode
  the packets back in the same tool for WAV previews — Homebrew ffmpeg may abort (exit 134) while libopus is fine.
- Mind the encoder lookahead (`OPUS_GET_LOOKAHEAD`, 312 samples): store it in the pack and drop it after a decoder
  reset, or every clip starts late. A host test that compares the mixer's output with the decoded preview catches it.
- Bitrate: 40 kbps coarsened short plucks to 5.6 dB waveform SNR; 64 kbps gave ~22 dB. Waveform SNR is meaningless for
  noise-like clips (whooshes, page flips: 1–12 dB and they sound right) — judge those by ear or spectrum.
- On the board: `espressif/esp_audio_codec` 2.6.0 has an ESP32-S31 prebuilt library (`esp_opus_dec_open/decode/reset`,
  raw packets, one decoder per voice). Vendoring only `lib/esp32s31` keeps it at 4 MB. Four decoders took 12.9 KB of
  internal RAM and the mixing task needs ~8.4 KB of stack (give 12 KB, log the high-water mark). Start the audio task
  after the UI has taken its fast SRAM buffers.
- A recorded pluck pitched per string (resampling the recording) replaces a synthesised tone; the user rejected the
  synthesised one as "垃圾". Keep each pack's `License.txt` next to the chosen `.ogg` files and a NOTICE.md.

## Choosing sounds the user will accept: research, then an audition page (Cloudling, 2026-09-22)

- Two palettes picked by me were rejected ("合成的太垃圾", then recorded Kenney UI clicks "太怪了，没有一个合适").
  What worked: research what good products do for *this character and these events*, then let the user choose by ear.
- Research rules that held for a soft pet character: musical rather than realistic (Monument Valley); every tonal cue
  in one key (the app's own notes — here the rainbow's C major pentatonic); the character's material as the body
  (cloud = bubbles, air, breath) with a quiet tonal sparkle on top (Sky's cloud fizz); give the pet a voice (a soft coo,
  used now and then, not on every touch); small speaker: high-pass ~300 Hz, cut ~4 kHz, equal loudness.
- Sources without login: Mixkit (`https://assets.mixkit.co/active_storage/sfx/<id>/<id>.wav`; free, commercial, no
  attribution, but no redistribution of unaltered files → keep the originals git-ignored, add a `--fetch`) and
  OpenGameArt CC0 (read the author from the page's "Author:" field for NOTICE). freesound and Pixabay need a login or
  block scripts. Ask once with the list, sizes and licences; then download.
- Audition page: render each candidate through the *same* renderer and codec round trip as the bake (Cloudling
  `tools/sfx_render.py` + `tools/sfx_audition.py`), 3–5 candidates per event with the reference and licence, a
  "no sound here" option, and a button that copies `event=choice` lines. Tune by the strongest partial onto the exact
  labelled note (folding to the nearest octave put "G5→C6" at G4→C5), and verify the tuning numerically.
- A local HTML file may not open for the user: publish it as a private Artifact (5.5 MB with embedded WAVs is fine).
- Bake straight from the chosen specs; identical clips can share one offset in the pack; add an RPC "play cue n" and
  check the board's played/errors counters for every cue, plus that the mic did not register the speaker as a blow.
