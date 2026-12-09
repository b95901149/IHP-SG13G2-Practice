import floorplan as fp, time
t=time.time()
B,inds=fp.fixed_blocks(1285)
ke=fp.KEval(inds)
print({n:(round(i['center'][0]),round(i['center'][1]),round(i['outer'])) for n,i in inds.items()})
for n,r in B.items(): print(n,r.tup())
# k of LT loop at few positions
for (cx,cy) in ((900,900),(900,1000),(1100,650),(1400,650),(700,1000)):
    lt,v=fp.vco_unit(cx,cy,'E')
    print(cx,cy,{k:round(x,5) for k,x in ke.k_loop(lt).items()})
# Lg Ld
import kextract as kx, math
print('LgLd',kx.mutual(ke.W['Lg'],ke.W['Ld'])/math.sqrt(ke.L['Lg']*ke.L['Ld']), 'LgLs',kx.mutual(ke.W['Lg'],ke.W['Ls'])/math.sqrt(ke.L['Lg']*ke.L['Ls']),'LdLs',kx.mutual(ke.W['Ld'],ke.W['Ls'])/math.sqrt(ke.L['Ld']*ke.L['Ls']))
print(time.time()-t)
