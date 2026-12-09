import json,sys,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in sys.argv[1:]:
    d=json.load(open(R+"/drc/%s.json"%n)); print("==",n,"DRC",d["total"])
    for k,v in d["violations"].items(): print("  ",k,v["count"],v["description"][:100])
    l=json.load(open(R+"/lvs/%s.json"%n)); print("   LVS",l["match"],l["top_status"],"lay",l["layout_devices"],"sch",l["schematic_devices"])
    for u in l["unmatched_devices"][:6]: print("    dev",u)
    for u in l["unmatched_nets"][:6]: print("    net",u)
