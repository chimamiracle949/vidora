"""
Media conversion (advanced feature) done in-container with ffmpeg.

For every uploaded clip we (1) probe its duration and (2) extract a poster
thumbnail as a JPEG. ffmpeg/ffprobe are installed in the Docker image, so this
processing runs inside the same horizontally-scaled container -- no external
media service required.
"""
import subprocess, tempfile, os, json


def probe_duration(video_path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", video_path],
            capture_output=True, text=True, timeout=60,
        )
        data = json.loads(out.stdout or "{}")
        return int(float(data.get("format", {}).get("duration", 0)))
    except Exception:
        return 0


def make_thumbnail(video_path, at_sec=1):
    """Return JPEG bytes of a single frame, or None if ffmpeg is unavailable."""
    fd, out_path = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(at_sec), "-i", video_path,
             "-frames:v", "1", "-vf", "scale=640:-1", out_path],
            capture_output=True, timeout=90,
        )
        if os.path.getsize(out_path) > 0:
            with open(out_path, "rb") as f:
                return f.read()
    except Exception:
        pass
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass
    return None


def process(video_path):
    """Return (duration_seconds, thumbnail_bytes_or_None)."""
    return probe_duration(video_path), make_thumbnail(video_path)
