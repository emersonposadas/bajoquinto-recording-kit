-- Balance aprobado, exclusivamente para sesiones nuevas, sin medios heredados.
local s = load_session(arg[1], arg[2])
assert(s)
local disp = PBD.GroupControlDisposition.NoGroup
local song = s:route_by_name('Cancion_Original')
local mic = s:route_by_name('Microfono')
local master = s:route_by_name('Master')
song:gain_control():set_value(0.024083376568385072, disp)
mic:gain_control():set_value(10^(-3/20), disp)
-- Ganancia lineal usada después del render aprobado: se incorpora una sola vez.
master:trim_control():set_value(10^(11/20), disp)
ARDOUR.LuaAPI.usleep(200000)
assert(math.abs(master:trim_control():get_value() - 10^(11/20)) < 0.00001, 'Trim +11 dB no admitido')
assert(math.abs(mic:gain_control():get_value() - 10^(-3/20)) < 0.00001)
assert(math.abs(song:gain_control():get_value() - 0.024083376568385072) < 0.00001)
s:save_state('')
print('STUDIO_INTEGRATED_OK')
close_session()
quit()
