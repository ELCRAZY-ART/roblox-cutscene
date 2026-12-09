# fetch_in_blender.py - run INSIDE the user's Blender (through the Blender MCP) to download avatar
# files to their disk. The cloud workspace usually cannot reach Roblox's CDN; their own machine can.
#   1. For each entry of downloads.json, ask Open Cloud for a temporary link:
#        open_cloud_invoke GET /asset-delivery-api/v1/assetId/<id>   scopes ["legacy-asset:manage"]
#      (the user must allow that scope in Studio: Assistant Settings -> MCP Permissions). The JSON
#      answer has a "location" URL that works for a short time.
#   2. Paste this file into an execute_blender_code call with JOBS filled in, e.g.
#        JOBS = [("https://...location...", "A_head.mesh"), ...];  FOLDER = r"C:\Users\me\Documents\MyFilm\assets"
#   3. Stage the folder into the workspace and run unpack_assets.py on it.
# This only reads from Roblox. It changes nothing in the game.
import os, urllib.request
def fetch(jobs, folder):
    os.makedirs(folder, exist_ok=True); done = []
    for url, name in jobs:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Encoding': 'gzip'})
        data = urllib.request.urlopen(req, timeout=60).read()
        open(os.path.join(folder, name), 'wb').write(data); done.append((name, len(data)))
    return done
# result = {"files": fetch(JOBS, FOLDER)}
