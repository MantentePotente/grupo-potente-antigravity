#!/usr/bin/env python3
"""
Removes baked-in red numbered pin circles from a 2D injector CAD line drawing
while preserving exact vector linework and dimension arrows using axial symmetry.
Zero external Python dependencies (uses macOS `sips` for PNG <-> BMP conversion).

Usage:
  python3 clean_cad_pins.py <input_cad.png> <output_cad_clean.png> [axis_x_override]
"""
import os
import sys
import struct
import subprocess
import tempfile
from collections import deque


def convert_with_sips(src: str, fmt: str, dst: str) -> None:
    if os.path.exists(dst):
        os.remove(dst)
    subprocess.run(
        ["sips", "-s", "format", fmt, src, "--out", dst],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python3 clean_cad_pins.py <input_cad.png> <output_cad_clean.png> [axis_x]")
        sys.exit(1)

    in_png = sys.argv[1]
    out_png = sys.argv[2]
    axis_override = float(sys.argv[3]) if len(sys.argv) >= 4 else None

    with tempfile.TemporaryDirectory() as tmp:
        in_bmp = os.path.join(tmp, "in.bmp")
        out_bmp = os.path.join(tmp, "out.bmp")
        convert_with_sips(in_png, "bmp", in_bmp)

        data = bytearray(open(in_bmp, "rb").read())
        offset = struct.unpack_from("<I", data, 10)[0]
        w, h = struct.unpack_from("<ii", data, 18)
        bpp = struct.unpack_from("<H", data, 28)[0]
        h_abs = abs(h)
        bpp_bytes = bpp // 8
        stride = ((w * bpp_bytes + 3) // 4) * 4

        def get_px(buf, x, y):
            ry = (h_abs - 1 - y) if h > 0 else y
            p = offset + ry * stride + x * bpp_bytes
            return buf[p], buf[p + 1], buf[p + 2]

        def set_px(x, y, b, g, r):
            ry = (h_abs - 1 - y) if h > 0 else y
            p = offset + ry * stride + x * bpp_bytes
            data[p] = b
            data[p + 1] = g
            data[p + 2] = r

        # Detect connected red pin blobs (R > 140, R-G > 40, R-B > 40)
        red_mask = [[False] * w for _ in range(h_abs)]
        for y in range(h_abs):
            for x in range(w):
                b, g, r = get_px(data, x, y)
                if r > 140 and (r - g) > 40 and (r - b) > 40:
                    red_mask[y][x] = True

        visited = [[False] * w for _ in range(h_abs)]
        blobs = []
        for y in range(h_abs):
            for x in range(w):
                if red_mask[y][x] and not visited[y][x]:
                    q = deque([(x, y)])
                    visited[y][x] = True
                    min_x = max_x = x
                    min_y = max_y = y
                    cnt = 0
                    while q:
                        cx, cy = q.popleft()
                        cnt += 1
                        if cx < min_x: min_x = cx
                        if cx > max_x: max_x = cx
                        if cy < min_y: min_y = cy
                        if cy > max_y: max_y = cy
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h_abs and red_mask[ny][nx] and not visited[ny][nx]:
                                visited[ny][nx] = True
                                q.append((nx, ny))
                    if cnt >= 40:
                        blobs.append((min_x, max_x, min_y, max_y))

        blobs.sort(key=lambda b: b[2])

        # Estimate injector vertical symmetry axis from lower 20% barrel walls unless overridden
        if axis_override is not None:
            axis_x = axis_override
        else:
            sample_y = int(h_abs * 0.80)
            dark_xs = [x for x in range(int(w * 0.25), int(w * 0.78)) if get_px(data, x, sample_y)[2] < 120]
            axis_x = (min(dark_xs) + max(dark_xs)) / 2.0 if dark_xs else w / 2.0

        print(f"CAD {w}x{h_abs} | axis_x={axis_x:.1f} | detected_pins={len(blobs)}")

        orig = bytes(data)
        for idx, (x0, x1, y0, y1) in enumerate(blobs, 1):
            cx = (x0 + x1) / 2.0
            cy = (y0 + y1) / 2.0
            rad = max(x1 - x0, y1 - y0) / 2.0 + 3.0
            print(f"  Pin {idx}: center=({cx:.1f},{cy:.1f}) pct=({cx/w*100:.1f}%, {cy/h_abs*100:.1f}%)")
            for y in range(max(0, int(cy - rad - 1)), min(h_abs, int(cy + rad + 2))):
                for x in range(max(0, int(cx - rad - 1)), min(w, int(cx + rad + 2))):
                    if (x - cx) ** 2 + (y - cy) ** 2 <= rad ** 2:
                        mx = int(round(2 * axis_x - x))
                        if 0 <= mx < w:
                            b, g, r = get_px(orig, mx, y)
                            # Avoid copying another red pin pixel if symmetric
                            if r > 140 and (r - g) > 40 and (r - b) > 40:
                                set_px(x, y, 255, 255, 255)
                            else:
                                set_px(x, y, b, g, r)

        open(out_bmp, "wb").write(data)
        os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
        convert_with_sips(out_bmp, "png", out_png)
        print(f"Saved clean CAD: {out_png}")


if __name__ == "__main__":
    main()
