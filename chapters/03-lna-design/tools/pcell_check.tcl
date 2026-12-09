# the lEstim/rEstim expressions copied verbatim from callbacks/inductor_cb.tcl (inductor_L); args: w s d nr in metres
foreach {tmpw tmps tmpd nr} $argv {
    set ro  [expr ($nr*($tmpw+$tmps)-$tmps)/($tmpd+$nr*($tmpw+$tmps)-$tmps)]
    set mu  [expr 3.1416*4*1e-7]
    set l [expr $mu*0.5*1.07*$nr*$nr*($tmpd+$nr*($tmpw+$tmps)-$tmps)*(log(2.29/$ro)+0.19*$ro*$ro)]
    set r [expr ($nr*($tmpd+$tmpw+($nr-1)*($tmps+$tmpw))*3.314+60e-6)/$tmpw*0.01]
    puts "$l $r"
}
