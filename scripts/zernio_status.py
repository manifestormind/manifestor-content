import os,json,sys,urllib.request
for pid in sys.argv[1].split(","):
    r=urllib.request.Request("https://zernio.com/api/v1/posts/"+pid,headers={"Authorization":"Bearer "+os.environ["ZERNIO_API_KEY"],"User-Agent":"x"})
    try:
        d=json.load(urllib.request.urlopen(r));p=d.get("post",d)
        pl=[(x.get("platform"),x.get("status"),x.get("platformPostUrl"),(x.get("errorMessage") or x.get("error") or "")[:150]) for x in p.get("platforms",[])]
        print(pid,"|",p.get("status"),"|",pl)
    except Exception as e: print(pid,"ERR",e)
