import sys, subprocess, numpy as np
v, y0 = sys.argv[1], int(sys.argv[2]); W = H = 576
p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", v, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
f = np.frombuffer(p, np.uint8).reshape(-1, H, W).astype(int); n = len(f); print("frames", n)
reg = f[:, y0:, :]; diff = np.abs(np.diff(reg, axis=0)).mean((1, 2)); ink = (reg < 200).mean((1, 2))
cuts = [0] + [i + 1 for i in range(n - 1) if diff[i] > 6] + [n]
for a, b in zip(cuts, cuts[1:]):
    if b - a >= 1: print(f"{a/30:6.2f}-{b/30:6.2f} ({b-a:3d}f) ink={ink[a:b].mean():.3f}")
if len(sys.argv) > 3:   # caption band: rows with black box
    cy0, cy1 = map(int, sys.argv[3].split(","))
    cap = (f[:, cy0:cy1, :] < 40).mean((1, 2)); prev = None
    for i in range(n):
        s = round(cap[i], 2)
        on = s > 0.02
        if on != prev: print(f"caption {'ON ' if on else 'off'} at {i/30:.2f} ({s})"); prev = on
