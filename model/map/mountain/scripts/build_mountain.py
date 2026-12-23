"""Download a real SwissALTI3D elevation grid and build a Blender terrain scene."""
import concurrent.futures
import json
import math
import os
import urllib.parse
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(SCRIPT_DIR)
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
# Approximate extent of the user's red box: Lake Thun to Stockhorn/Niesen.
X0, Y0 = 2596500, 1169500  # LV95 (EPSG:2056), southwest corner
WIDTH, HEIGHT = 24000, 24000
N = 160

def get_row(j):
    y = Y0 + HEIGHT * j / (N - 1)
    coords = [[X0, round(y)], [X0 + WIDTH, round(y)]]
    geom = json.dumps({"type": "LineString", "coordinates": coords}, separators=(",", ":"))
    url = "https://api3.geo.admin.ch/rest/services/profile.json?" + urllib.parse.urlencode({
        "geom": geom, "sr": "2056", "elevation_models": "DTM2", "nb_points": str(N)
    })
    req = urllib.request.Request(url, headers={"User-Agent": "MountainTerrainBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=40) as response:
        data = json.load(response)
    # profile.json exposes elevations in the `ranges` array.
    if isinstance(data, list):
        return [float(v["alts"]["DTM2"]) for v in data]
    for key in ("ranges", "profile", "heights"):
        if key in data:
            vals = data[key]
            if vals and isinstance(vals[0], dict):
                vals = [v.get("alts", {}).get("DTM2", v.get("z", v.get("height"))) for v in vals]
            return [float(v) for v in vals]
    raise RuntimeError("Unexpected swisstopo profile response: " + str(data)[:500])

def main():
    print("Sampling swissALTI3D...")
    grid = [None] * N
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(get_row, j): j for j in range(N)}
        for f in concurrent.futures.as_completed(futures):
            j = futures[f]
            row = f.result()
            if len(row) != N:
                raise RuntimeError(f"Row {j}: expected {N} heights, got {len(row)}")
            grid[j] = row
            if j % 20 == 0: print(f"Rows received: {sum(r is not None for r in grid)}/{N}")
    with open(os.path.join(OUT, "elevation_grid.json"), "w", encoding="utf-8") as f:
        json.dump({"source": "swisstopo swissALTI3D DTM2", "crs": "EPSG:2056", "origin": [X0,Y0], "size_m": [WIDTH,HEIGHT], "grid": grid}, f)
    print("Saved elevation grid")
    import subprocess
    subprocess.run([BLENDER, "--background", "--python", os.path.join(SCRIPT_DIR,"create_scene.py")], check=True)

if __name__ == "__main__": main()
