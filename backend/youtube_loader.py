import os
import re
import yt_dlp


def extract_youtube_id(url: str) -> str:
    """Extracts a clean 11-character YouTube video ID from standard, Shorts, or youtu.be URLs."""
    pattern = r"(?:v=|\/|shorts\/)([0-9A-Za-z_-]{11})"
    match = re.search(pattern, url)
    if match:
        return f"yt_{match.group(1)}"
    return f"yt_{abs(hash(url)) % 1000000}"


def download_youtube_video(url: str, output_dir: str = "data/videos") -> tuple[str, str, str]:
    """Downloads a single-stream YouTube video using Android client fallback (no FFmpeg needed)."""
    os.makedirs(output_dir, exist_ok=True)
    video_id = extract_youtube_id(url)
    output_path = os.path.join(output_dir, f"{video_id}.mp4")

    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        return video_id, output_path, video_id

    ydl_opts = {
        "format": "b/best",
        "outtmpl": output_path,
        "nocheckcertificate": True,
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "retries": 3,
        "fragment_retries": 3,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "tv", "web"],
            }
        },
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get("title", video_id)

    if not os.path.exists(output_path):
        raise FileNotFoundError(f"Download completed but video file was not created at {output_path}")

    return video_id, output_path, title