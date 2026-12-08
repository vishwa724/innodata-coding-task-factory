"""Lay a recorded voice-over onto the walkthrough video, one recording per scene.

    python3 fit_voice.py <voice-dir> walkthrough_voiced.mp4

<voice-dir> holds one file per block of VOICEOVER.md, named by block number: 01.m4a, 02.m4a, ...
16.m4a (m4a, wav, aiff, mp3 or caf). Each scene is shown for as long as its recording needs
(half a second of lead-in, the recording, then a short pause) and never shorter than in the silent
video; a block with no recording keeps its silent length. Run build_video.py first: this script
reuses its frames (frames.txt).
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAD, TAIL = 0.5, 0.7          # seconds of silence before and after each recording
EXTS = (".m4a", ".wav", ".aiff", ".aif", ".mp3", ".caf")


def scenes() -> list[tuple[str, float]]:
    """(frame file, seconds) per scene, from the silent build's ffmpeg concat list."""
    out, frame = [], None
    for line in (HERE / "frames.txt").read_text().splitlines():
        if line.startswith("file "):
            frame = line[5:].strip().strip("'")
        elif line.startswith("duration ") and frame:
            out.append((frame, float(line.split()[1])))
            frame = None
    return out


def length(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def main() -> None:
    voice_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    plan = scenes()
    tmp = Path(tempfile.mkdtemp(prefix="voice-"))
    concat_v, concat_a, report = [], [], []
    for i, (frame, silent) in enumerate(plan, start=1):
        rec = next((voice_dir / f"{i:02d}{e}" for e in EXTS if (voice_dir / f"{i:02d}{e}").exists()), None)
        seg = tmp / f"{i:02d}.wav"
        if rec:
            spoken = length(rec)
            dur = round(max(silent, LEAD + spoken + TAIL), 2)
            # Mono 48 kHz, a gentle high-pass against rumble, delayed by LEAD and padded to dur.
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(rec), "-af",
                            f"highpass=f=80,adelay={int(LEAD * 1000)}:all=1,apad=whole_dur={dur}",
                            "-t", str(dur), "-ac", "1", "-ar", "48000", str(seg)], check=True)
            report.append(f"{i:02d}  voice {spoken:5.1f}s  scene {silent:4.0f}s -> {dur:5.1f}s")
        else:
            dur = silent
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "anullsrc=r=48000:cl=mono", "-t", str(dur), str(seg)], check=True)
            report.append(f"{i:02d}  no recording         scene {silent:4.0f}s (silent)")
        concat_v.append(f"file '{frame}'\nduration {dur}")
        concat_a.append(f"file '{seg}'")
    total = sum(float(v.rsplit(" ", 1)[1]) for v in concat_v)
    concat_v.append(f"file '{plan[-1][0]}'")  # ffmpeg's concat demuxer needs the last frame twice
    (tmp / "video.txt").write_text("\n".join(concat_v) + "\n")
    (tmp / "audio.txt").write_text("\n".join(concat_a) + "\n")
    audio = tmp / "voice.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                    str(tmp / "audio.txt"), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "48000", str(audio)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                    str(tmp / "video.txt"), "-i", str(audio), "-map", "0:v", "-map", "1:a",
                    # Same frame treatment as build_video.py: 1920x1080, letterboxed on white.
                    "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,"
                           "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=white,format=yuv420p",
                    "-r", "30", "-c:v", "libx264", "-crf", "23", "-c:a", "aac", "-b:a", "160k",
                    "-t", str(round(total, 2)), "-movflags", "+faststart", str(out)], check=True)
    print("\n".join(report))
    print(f"wrote {out} ({length(out):.0f} s)")


if __name__ == "__main__":
    main()
