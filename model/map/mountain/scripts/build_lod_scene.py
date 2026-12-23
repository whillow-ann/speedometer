"""Build spaced near/mid/far terrain collections from swisstopo elevation profiles."""
import concurrent.futures, json, os, time, urllib.parse, urllib.request, subprocess
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
HERE=os.path.dirname(SCRIPT_DIR)
BLENDER=r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
# LV95 windows within the Thun/Stockhorn/Niesen region.
# All three tiers describe the same 24 km square. Only sample density differs.
AREAS={"UltraNear":(2596500,1169500,24000,24000,1024),"Near":(2596500,1169500,24000,24000,768),"Mid":(2596500,1169500,24000,24000,512)}
def getrow(args):
 name,x0,y0,w,h,n,j=args; y=round(y0+h*j/(n-1))
 geom=json.dumps({"type":"LineString","coordinates":[[x0,y],[x0+w,y]]},separators=(",",":"))
 url="https://api3.geo.admin.ch/rest/services/profile.json?"+urllib.parse.urlencode({"geom":geom,"sr":"2056","elevation_models":"DTM2","nb_points":str(n)})
 req=urllib.request.Request(url,headers={"User-Agent":"MountainTerrainBuilder/1.0"})
 last=None
 for attempt in range(5):
  try:
   with urllib.request.urlopen(req,timeout=90) as r: data=json.load(r)
   return name,j,[float(p["alts"]["DTM2"]) for p in data]
  except Exception as e:
   last=e; time.sleep(1+attempt*2)
 raise RuntimeError(f"Profile row {j} failed after retries: {last}")
def main():
 previous=os.path.join(HERE,"lod_elevation_data.json")
 if os.path.exists(previous):
  with open(previous,encoding="utf8") as f: old=json.load(f)
  grids=old["grids"]
 else:
  grids={"Far":json.load(open(os.path.join(HERE,"elevation_grid.json"),encoding="utf8"))["grid"]}
 tasks=[]
 for name,(x,y,w,h,n) in AREAS.items():
  if name not in grids: tasks += [(name,x,y,w,h,n,j) for j in range(n)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
  futures=[pool.submit(getrow,t) for t in tasks]
  for k,f in enumerate(concurrent.futures.as_completed(futures),1):
   name,j,row=f.result()
   if name not in grids: grids[name]=[None]*AREAS[name][-1]
   grids[name][j]=row
   if k%64==0: print(f"Detailed profiles {k}/{len(tasks)}",flush=True)
 meta={"source":"swisstopo swissALTI3D DTM2","crs":"EPSG:2056","areas":{k:{"origin":[*v[:2]],"size_m":[*v[2:4]],"samples":v[4]} for k,v in AREAS.items()},"grids":grids}
 with open(os.path.join(HERE,"lod_elevation_data.json"),"w",encoding="utf8") as f: json.dump(meta,f)
 subprocess.run([BLENDER,"--background","--python",os.path.join(SCRIPT_DIR,"create_lod_scene.py")],check=True)
if __name__=="__main__": main()
