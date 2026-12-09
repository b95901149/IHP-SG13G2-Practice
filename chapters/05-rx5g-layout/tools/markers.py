import sys,glob,os
import xml.etree.ElementTree as ET
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n=sys.argv[1]; rules=sys.argv[2:]
for f in (glob.glob(R+"/drc/%s/*_full.lyrdb"%n) or glob.glob(R+"/drc/%s/*.lyrdb"%n)):
    r=ET.parse(f).getroot()
    for it in r.iter("item"):
        c=(it.findtext("category") or "").strip("'")
        if not rules or c in rules:
            print(c, it.findtext("cell"), " | ".join(v.text for v in it.iter("value"))[:200])
