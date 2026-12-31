import json, os, urllib.request, urllib.parse
from pathlib import Path
p=Path("media.json")
old=json.loads(p.read_text())
items={x["url"]:x for x in old}
def get(url,headers={}):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=30) as r:
        return json.load(r)
def add(source,url,date,caption,image=""):
    if url.startswith("https://") and date:
        items[url]={"source":source,"url":url,"date":date,"title":caption.splitlines()[0][:140] if caption else source,"description":caption[:600],"image":image}
token=os.getenv("INSTAGRAM_ACCESS_TOKEN")
if token:
    try:
        q=urllib.parse.urlencode({"fields":"id,caption,media_type,media_url,thumbnail_url,permalink,timestamp","limit":50,"access_token":token})
        url="https://graph.instagram.com/me/media?"+q
        while url:
            data=get(url)
            for x in data.get("data",[]):
                add("Instagram",x["permalink"],x["timestamp"],x.get("caption",""),x.get("thumbnail_url") or (x.get("media_url","") if x.get("media_type")!="VIDEO" else ""))
            url=data.get("paging",{}).get("next")
    except Exception as e:
        print("Instagram sync failed:",type(e).__name__)
else:
    print("Instagram: missing authorization")
# LinkedIn and Lattes can be imported from an authorized normalized JSON feed.
for source,key in [("LinkedIn","LINKEDIN_FEED_URL"),("Lattes","LATTES_FEED_URL")]:
    url=os.getenv(key)
    if not url:
        print(source+": missing authorized feed")
        continue
    try:
        for x in get(url):
            add(source,x["url"],x["date"],x.get("description") or x.get("title",""),x.get("image",""))
    except Exception as e:
        print(source+" sync failed:",type(e).__name__)
p.write_text(json.dumps(sorted(items.values(),key=lambda x:x["date"],reverse=True),ensure_ascii=False,indent=2)+"\n")
