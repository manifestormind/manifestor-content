"""Brand Facebook Page only, through its own Page token (never the owner's profile). python3 scripts/fb_page_info.py read | set
set writes the public texts of state/brand-links.json: about, website, description. Prints only public fields."""
import json, os, sys, urllib.parse, urllib.request
PAGE = os.environ.get("FB_PAGE_ID") or "1388556527676541"; T = os.environ["FB_PAGE_TOKEN"]; G = "https://graph.facebook.com/v26.0/"
def call(path, data=None, get=False):
    q = urllib.parse.urlencode({**(data or {}), "access_token": T})
    try: return json.load(urllib.request.urlopen(urllib.request.Request(G + path + ("?" + q if get else ""), data=None if get else q.encode()), timeout=60))
    except urllib.error.HTTPError as e: return {"_error": e.code, "_msg": e.read().decode()[:400].replace(T, "***")}
F = "name,username,link,about,website,description,category,followers_count,cover{source}"
def show(): print(json.dumps(call(PAGE, {"fields": F}, get=True), ensure_ascii=False, indent=1))
if __name__ == "__main__":
    show()
    if "set" in sys.argv:
        for k, v in json.load(open("state/brand-links.json"))["facebook_page"].items(): print("set", k, call(PAGE, {k: v}))
        show()
