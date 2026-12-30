"""Post-render integrity checks for the final MP4 and scene assets."""
import json
import subprocess
from pathlib import Path
from PIL import Image

out = Path("output")
video = out / "sonex-reel.mp4"
if not video.is_file() or video.stat().st_size < 100_000:
    raise SystemExit("QA FAILED: MP4 is missing or unexpectedly small.")

probe = subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
    check=True, capture_output=True, text=True,
)
data = json.loads(probe.stdout)
streams = data.get("streams", [])
video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
if not video_stream:
    raise SystemExit("QA FAILED: MP4 has no video stream.")
if not audio_stream:
    raise SystemExit("QA FAILED: MP4 has no audio stream.")
width, height = int(video_stream["width"]), int(video_stream["height"])
if (width, height) not in {(1080, 1920), (1920, 1080)}:
    raise SystemExit(f"QA FAILED: unexpected resolution {width}x{height}.")
duration = float(data["format"].get("duration", 0))
audio_duration = float(audio_stream.get("duration") or duration)
video_duration = float(video_stream.get("duration") or duration)
if duration < 5 or abs(audio_duration - video_duration) > 2.0:
    raise SystemExit(f"QA FAILED: invalid duration or A/V mismatch ({duration:.2f}s).")

scenes = sorted(out.glob("scene-*.jpg"))
if not scenes:
    raise SystemExit("QA FAILED: no rendered scene images.")
for scene in scenes:
    with Image.open(scene) as im:
        im.verify()
    with Image.open(scene) as im:
        if im.width < 512 or im.height < 512:
            raise SystemExit(f"QA FAILED: scene too small: {scene.name}")

# Decode every video frame and audio packet, not just container metadata.
subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(video), "-f", "null", "-"],
    check=True, capture_output=True, text=True,
)
report = {
    "status": "passed",
    "video": video.name,
    "bytes": video.stat().st_size,
    "duration_seconds": round(duration, 2),
    "resolution": f"{width}x{height}",
    "video_codec": video_stream.get("codec_name"),
    "audio_codec": audio_stream.get("codec_name"),
    "scene_count": len(scenes),
    "checks": ["mp4_exists", "video_stream", "audio_stream", "resolution", "duration", "av_sync", "scene_images", "full_ffmpeg_decode"],
}
(out / "qa-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
