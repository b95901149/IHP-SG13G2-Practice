# Batch netlisting inside Xvfb:   xschem --rcfile <PDK xschemrc> --script netlist.tcl <file.sch>
# env: NL_DIR = output folder (default ./simulations), NL_SAVE=1 also writes <name>.save (op-variable list,
# same as the PDK test benches' "Create FET and BIP .save file" menu entry).
after 2500 {
  if {[catch {
    set ::keep_symbols 0
    set netlist_dir [expr {[info exists env(NL_DIR)] ? $env(NL_DIR) : [file normalize [pwd]/simulations]}]
    file mkdir $netlist_dir
    if {[info exists env(NL_SAVE)] && $env(NL_SAVE)} {
      write_data [save_params] $netlist_dir/[file rootname [file tail [xschem get current_name]]].save
    }
    xschem netlist
    puts "netlist: $netlist_dir/[file rootname [file tail [xschem get current_name]]].spice"
  } err]} { puts "ERR: $err" }
  xschem set_modify 0
  exit
}
