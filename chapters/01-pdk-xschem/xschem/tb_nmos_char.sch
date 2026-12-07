v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 2 640 -720 1280 -160 {flags=graph
y1=0
y2=0.0015
ypos1=0
ypos2=2
divy=5
subdivy=1
unity=m
x1=0
x2=1.2
divx=6
subdivx=1
xlabmag=1.0
ylabmag=1.0
node="i(id)"
color=4
dataset=-1
unitx=1
logx=0
logy=0
}
T {sg13_lv_nmos I-V characterization (Id - VDS, VGS = 0.3 ... 0.9 V)} 40 -840 0 0 0.6 0.6 {}
T {Ctrl + left click the green arrow to load the waveform after simulation} 800 -775 0 0 0.3 0.3 {}
N 250 -160 250 -140 {lab=GND}
N 250 -250 250 -220 {lab=G}
N 380 -220 380 -160 {lab=GND}
N 510 -220 510 -160 {lab=GND}
N 380 -340 380 -280 {lab=D}
N 510 -340 510 -280 {lab=D}
N 380 -340 510 -340 {lab=D}
N 380 -250 450 -250 {lab=GND}
N 450 -250 450 -160 {lab=GND}
N 250 -250 340 -250 {lab=G}
C {sg13g2_pr/sg13_lv_nmos.sym} 360 -250 0 0 {name=M1
l=0.13u
w=10u
ng=2
m=1
model=sg13_lv_nmos
spiceprefix=X
}
C {devices/vsource.sym} 250 -190 0 0 {name=VG value=0.6 savecurrent=false}
C {devices/vsource.sym} 510 -250 0 0 {name=VD value=0.6 savecurrent=false}
C {devices/gnd.sym} 380 -160 0 0 {name=l1 lab=GND}
C {devices/gnd.sym} 250 -140 0 0 {name=l2 lab=GND}
C {devices/gnd.sym} 510 -160 0 0 {name=l3 lab=GND}
C {devices/gnd.sym} 450 -160 0 0 {name=l4 lab=GND}
C {devices/lab_pin.sym} 250 -250 0 0 {name=p1 sig_type=std_logic lab=G}
C {devices/lab_pin.sym} 380 -340 0 0 {name=p2 sig_type=std_logic lab=D}
C {devices/code_shown.sym} 40 -90 0 0 {name=MODELS only_toplevel=true
format="tcleval( @value )"
value="
.lib $::SG13G2_MODELS/cornerMOSlv.lib mos_tt
"}
C {devices/code_shown.sym} 40 -760 0 0 {name=NGSPICE only_toplevel=true
value="
.control
save all
op
echo ===== M1 @ VGS=0.6 V, VDS=0.6 V =====
print @n.xm1.nsg13_lv_nmos[ids] @n.xm1.nsg13_lv_nmos[vth]
print @n.xm1.nsg13_lv_nmos[vdss] @n.xm1.nsg13_lv_nmos[gm]
print @n.xm1.nsg13_lv_nmos[gds]
dc VD 0 1.2 0.01 VG 0.3 0.9 0.1
let id = -i(VD)
write tb_nmos_char.raw id
.endc
"}
C {devices/launcher.sym} 660 -770 0 0 {name=h1
descr="Load waves"
tclcommand="xschem raw_read $netlist_dir/tb_nmos_char.raw dc"
}
