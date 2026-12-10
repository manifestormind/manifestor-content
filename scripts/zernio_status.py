import os,json,sys,urllib.request
r=urllib.request.Request("https://zernio.com/api/v1/posts/"+sys.argv[1],headers={"Authorization":"Bearer "+os.environ["ZERNIO_API_KEY"],"User-Agent":"x"})
d=json.load(urllib.request.urlopen(r));p=d.get("post",d)
print("status:",p.get("status"));print("platforms:",json.dumps(p.get("platforms"))[:800])
