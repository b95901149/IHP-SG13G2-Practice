import rxsim, json
cases=[("rsil",1,2),("rsil",1,10),("rsil",2,10),("rsil",2,30),("rppd",1,2),("rppd",1,10),("rppd",2,20),("rhigh",1,1),("rhigh",1,3),("rhigh",1,10),("rhigh",1,30),("rhigh",0.5,10)]
body=""
for i,(m,w,l) in enumerate(cases):
    body+=f"Va{i} a{i} 0 1\nXr{i} a{i} 0 0 {m} w={w}u l={l}u\n"
body+=".control\nop\n"+"".join(f"let r{i}=abs(v(a{i})/i(va{i}))\nprint r{i}\n" for i in range(len(cases)))+".endc\n"
r=rxsim.run(body,swsoa=False)
res={}
for i,c in enumerate(cases): res[f"{c[0]}_w{c[1]}_l{c[2]}"]=r["meas"][f"r{i}"]
print(json.dumps(res,indent=0))
