"""Mux actual browser capture and local synthetic narration; validate all media."""

import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "submission/GHCI-Round2"
TMP = ROOT / "tmp/submission-video"


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True)


def probe(path):
    return json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ]
        ).stdout
    )


def main():
    capture = json.loads((TMP / "capture.json").read_text())
    scenes = json.loads((OUT / "video-scenes.json").read_text())
    total = sum(s["seconds"] for s in scenes)
    assert 180 <= total <= 300
    parts = []
    for i, scene in enumerate(scenes):
        src = TMP / "audio" / f"scene-{i}.wav"
        actual = float(probe(src)["format"]["duration"])
        assert actual <= scene["seconds"], f"Narration would be clipped: {i}"
        padded = TMP / "audio" / f"padded-{i}.wav"
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(src),
                "-af",
                "apad",
                "-t",
                str(scene["seconds"]),
                "-ac",
                "1",
                "-ar",
                "44100",
                str(padded),
            ]
        )
        parts.append("file '" + padded.as_posix() + "'")
    (TMP / "concat.txt").write_text("\n".join(parts) + "\n")
    audio = TMP / "narration.wav"
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(TMP / "concat.txt"),
            "-c",
            "copy",
            str(audio),
        ]
    )
    final = OUT / "CrashTest_AI_GHCI_Round2_Demo.mp4"
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            capture["videoPath"],
            "-i",
            str(audio),
            "-t",
            str(total),
            "-vf",
            "fps=20,scale=1280:720:flags=lanczos",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "fast",
            "-crf",
            "26",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(final),
        ]
    )
    info = probe(final)
    assert 180 <= float(info["format"]["duration"]) <= 300
    assert final.stat().st_size < 100_000_000
    assert {"video", "audio"} <= {s["codec_type"] for s in info["streams"]}
    run(["ffmpeg", "-v", "error", "-i", str(final), "-f", "null", "-"])
    levels = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(final),
            "-vn",
            "-af",
            "volumedetect",
            "-f",
            "null",
            "-",
        ]
    ).stderr
    frameDir = OUT / "video-checks"
    frameDir.mkdir(exist_ok=True)
    for seconds in [15, 65, 95, 135, 180, 228, 265]:
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-ss",
                str(seconds),
                "-i",
                str(final),
                "-frames:v",
                "1",
                str(frameDir / f"frame-{seconds}.png"),
            ]
        )
    result = {
        "file": str(final),
        "durationSeconds": float(info["format"]["duration"]),
        "bytes": final.stat().st_size,
        "streams": [
            {
                k: s.get(k)
                for k in [
                    "codec_type",
                    "codec_name",
                    "width",
                    "height",
                    "sample_rate",
                    "channels",
                ]
            }
            for s in info["streams"]
        ],
        "fullDecodePassed": True,
        "narration": "Microsoft David Desktop, local Windows synthetic speech. No music.",
        "provenance": capture["disclosure"],
        "paidInferenceCalls": 0,
        "audioLevels": [
            line.strip()
            for line in levels.splitlines()
            if "mean_volume" in line or "max_volume" in line
        ],
        "playback": "Pending actual HTML video check",
    }
    (OUT / "video-validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
