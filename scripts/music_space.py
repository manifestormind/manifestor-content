"""Our original music on the official public ACE-Step Space (XL 4B model, MIT, free). Usage: python scripts/music_space.py api | gen <recipe> [seed]"""
import sys, json, os
from gradio_client import Client
c = Client("ACE-Step/Ace-Step-v1.5", download_files="/tmp/sp")
api = c.view_api(return_format="dict", print_info=False)
if sys.argv[1] == "api":
    for k, v in api["named_endpoints"].items():
        P = v["parameters"]; print("##", k, len(P))
        if len(P) > 15 or "gen" in k:
            for p in P: print("  ", p["parameter_name"], "|", p["label"], "|", str(p.get("parameter_default"))[:70], "|", str(p["python_type"].get("type"))[:60])
