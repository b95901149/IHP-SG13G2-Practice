# Xschem screenshot driver (run by tools/shoot.sh inside Xvfb):
#   cd xschem && xschem --script ../tools/shots.tcl
# Every step = one PNG in $env(SHOT_OUT).
set OUT $env(SHOT_OUT)
set PDKX $env(PDK_ROOT)/$env(PDK)/libs.tech/xschem
set TB [file normalize [pwd]/tb_nmos_char.sch]

proc wait {ms} { after $ms [list [info coroutine]]; yield }
proc snap {name} { update; exec import -window root $::OUT/$name.png; puts "shot $name" }
proc shot {name {ms 900}} { update; wait $ms; snap $name }
proc win {} { wm geometry . 1580x960+0+0; update }

proc main {} {
  global PDKX TB netlist_dir
  win
  wait 1500
  set ::keep_symbols 0

  # ---- 1. the PDK's own test-bench index (every device family on one page) ----
  xschem load $PDKX/sg13g2_tests/IHP_testcases.sch
  xschem zoom_full
  shot x01_pdk_tests_index

  # ---- 2. one PDK MOS test bench, opened unmodified ----
  xschem load $PDKX/sg13g2_tests/dc_lv_nmos.sch
  xschem zoom_full
  shot x02_pdk_test_lv_nmos

  # ---- 3. our test bench, netlist, simulate (batch ngspice), waveform ----
  xschem load $TB
  xschem zoom_full
  shot x03_tb_complete
  xschem netlist
  exec sh -c "cd '$netlist_dir' && ngspice -b tb_nmos_char.spice > run.log 2>&1"
  xschem raw_read $netlist_dir/tb_nmos_char.raw dc
  xschem redraw
  shot x04_waves 1500
  xschem set_modify 0
  exit
}
coroutine run main
