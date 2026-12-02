"""Shared colours, fonts and video helpers for the animation scripts."""
import shutil
import subprocess
from pathlib import Path

from PIL import ImageFont

# Palette (matches the slides)
INK = (18, 24, 38)
PANEL = (30, 38, 56)
PAPER = (244, 239, 228)
SOFT = (184, 194, 214)
DIJ = (91, 141, 239)    # Dijkstra = blue
AST = (242, 140, 56)    # A* = orange
WALL = (90, 100, 120)
START = (61, 220, 151)
GOAL = (255, 92, 122)

_FONT_CANDIDATES = {
    "bold": [
        "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",  # macOS
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "regular": [
        "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
}


def font(size: int, weight: str = "regular"):
    for p in _FONT_CANDIDATES[weight]:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size=size)


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


class VideoWriter:
    """Pipe PIL frames into ffmpeg -> MP4. Also makes a GIF preview."""

    def __init__(self, path: str, size: tuple[int, int], fps: int = 30):
        if not shutil.which("ffmpeg"):
            raise SystemExit("ffmpeg is required: brew install ffmpeg / apt install ffmpeg")
        self.path, self.size, self.fps = path, size, fps
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
            stdin=subprocess.PIPE,
        )

    def write(self, img, repeat: int = 1):
        data = img.convert("RGB").tobytes()
        for _ in range(repeat):
            self.proc.stdin.write(data)

    def close(self, gif_path: str | None = None, gif_width: int = 960, gif_fps: int = 15):
        self.proc.stdin.close()
        self.proc.wait()
        if gif_path:
            vf = f"fps={gif_fps},scale={gif_width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", self.path,
                            "-vf", vf, gif_path], check=True)
