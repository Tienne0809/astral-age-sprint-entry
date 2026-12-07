"""make.fun entrypoint: hand in the sheet of stills for Astral Age Sprint.

Copies keyframes.jpg (the 8-still sheet of video.mp4, made with the
exact commands from competition.yaml) to /output/entry.png and
prints that path. Standard library only.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    src = os.path.join(HERE, "keyframes.jpg")
    if not os.path.isfile(src):
        raise SystemExit("keyframes.jpg missing next to main.py")
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
