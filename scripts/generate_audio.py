#!/usr/bin/env python3
"""Generate JLPT N5 2026.12 Listening MP3s using edge-tts and ffmpeg."""

import asyncio
import json
import os
import shutil
import subprocess
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "questions.json"
AUDIO_DIR = ROOT / "audio"
TMP_DIR = ROOT / ".tmp_audio"

VOICES = {
    "N": {"voice": "ja-JP-NanamiNeural", "rate": "-6%", "pitch": "-2Hz"},
    "F": {"voice": "ja-JP-NanamiNeural", "rate": "-2%", "pitch": "+4Hz"},
    "M": {"voice": "ja-JP-KeitaNeural", "rate": "-2%", "pitch": "+0Hz"},
}

NUM_JP = {
    1: "いちばん。",
    2: "にばん。",
    3: "さんばん。",
    4: "よんばん。",
    5: "ごばん。",
    6: "ろくばん。",
    7: "ななばん。",
}


def run_ffmpeg(args: list[str]) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", *args],
        check=True,
    )


def make_silence(path: Path, duration: float) -> None:
    run_ffmpeg([
        "-f", "lavfi",
        "-i", f"anullsrc=r=24000:cl=mono",
        "-t", f"{duration:.2f}",
        "-c:a", "pcm_s16le",
        str(path),
    ])


def make_chime(path: Path) -> None:
    # Subtle JLPT-like soft two-tone chime
    run_ffmpeg([
        "-f", "lavfi",
        "-i", "sine=frequency=784:duration=0.14",
        "-f", "lavfi",
        "-i", "sine=frequency=1046.5:duration=0.22",
        "-filter_complex",
        "[0:a]afade=t=in:st=0:d=0.02,afade=t=out:st=0.06:d=0.08,volume=0.18[a0];"
        "[1:a]afade=t=in:st=0:d=0.02,afade=t=out:st=0.10:d=0.12,volume=0.18[a1];"
        "[a0][a1]concat=n=2:v=0:a=1[out]",
        "-map", "[out]",
        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le",
        str(path),
    ])


async def tts_to_wav(text: str, role: str, out_wav: Path, sem: asyncio.Semaphore) -> None:
    cfg = VOICES[role]
    raw_mp3 = out_wav.with_suffix(".raw.mp3")
    async with sem:
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(
                    text,
                    cfg["voice"],
                    rate=cfg["rate"],
                    pitch=cfg["pitch"],
                )
                await comm.save(str(raw_mp3))
                break
            except Exception as exc:
                if attempt == 2:
                    raise RuntimeError(f"TTS failed for '{text}': {exc}") from exc
                await asyncio.sleep(1.5 * (attempt + 1))

    run_ffmpeg([
        "-i", str(raw_mp3),
        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le",
        str(out_wav),
    ])
    raw_mp3.unlink(missing_ok=True)


async def build_question(q: dict, silences: dict[str, Path], chime: Path, sem: asyncio.Semaphore) -> None:
    qid = q["id"]
    out_mp3 = AUDIO_DIR / f"{qid}.mp3"
    if out_mp3.exists() and out_mp3.stat().st_size > 2000:
        print(f"[skip] {qid}.mp3 already exists")
        return

    qtmp = TMP_DIR / qid
    qtmp.mkdir(parents=True, exist_ok=True)

    segments: list[Path] = []
    tasks = []
    idx = 0

    def add_tts(text: str, role: str) -> None:
        nonlocal idx
        idx += 1
        wav = qtmp / f"seg_{idx:02d}.wav"
        segments.append(wav)
        tasks.append(tts_to_wav(text, role, wav, sem))

    segments.append(chime)
    segments.append(silences["0.4"])
    add_tts(NUM_JP[q["num"]], "N")
    segments.append(silences["0.7"])

    mondai = q["mondai"]
    if mondai in (1, 2):
        add_tts(q["intro"], "N")
        segments.append(silences["1.0"])
        for turn in q["dialogue"]:
            add_tts(turn["text"], turn["speaker"])
            segments.append(silences["0.45"])
        segments.append(silences["0.6"])
        add_tts(q["questionRepeat"], "N")
        segments.append(silences["2.5"])
    elif mondai == 3:
        add_tts(q["intro"], "N")
        segments.append(silences["0.9"])
        for opt in q["spokenOptions"]:
            # Speak option number cleanly then sentence
            num_part, body = opt.split(" ", 1)
            add_tts(f"{num_part}。", "M")
            segments.append(silences["0.35"])
            add_tts(body, "M")
            segments.append(silences["0.8"])
        segments.append(silences["2.0"])
    elif mondai == 4:
        p_spk = q.get("promptSpeaker", "F")
        r_spk = "M" if p_spk == "F" else "F"
        add_tts(q["prompt"], p_spk)
        segments.append(silences["0.85"])
        for opt in q["spokenOptions"]:
            num_part, body = opt.split(" ", 1)
            add_tts(f"{num_part}。", r_spk)
            segments.append(silences["0.35"])
            add_tts(body, r_spk)
            segments.append(silences["0.8"])
        segments.append(silences["2.0"])

    await asyncio.gather(*tasks)

    concat_list = qtmp / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in segments),
        encoding="utf-8",
    )

    run_ffmpeg([
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list),
        "-c:a", "libmp3lame", "-b:a", "64k", "-ar", "24000", "-ac", "1",
        str(out_mp3),
    ])
    print(f"[ok] {qid}.mp3 ({out_mp3.stat().st_size // 1024} KB)")


async def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    silences = {}
    for d in ("0.35", "0.4", "0.45", "0.6", "0.7", "0.8", "0.85", "0.9", "1.0", "2.0", "2.5"):
        p = TMP_DIR / f"sil_{d}.wav"
        make_silence(p, float(d))
        silences[d] = p

    chime = TMP_DIR / "chime.wav"
    make_chime(chime)

    sem = asyncio.Semaphore(4)
    for q in data["questions"]:
        await build_question(q, silences, chime, sem)

    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print("All 24 JLPT N5 Listening MP3s generated successfully!")


if __name__ == "__main__":
    asyncio.run(main())
