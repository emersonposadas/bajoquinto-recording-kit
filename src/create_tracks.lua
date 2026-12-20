local add_vocal_eq = dofile(assert(arg[3], 'Falta el módulo de EQ vocal'))
local s = load_session(arg[1], arg[2])
assert(s, 'No se pudo cargar la sesión')
s:new_audio_track(2, 2, ARDOUR.RouteGroup(), 1, 'Cancion_Original', -1, ARDOUR.TrackMode.Normal, true)
s:new_audio_track(1, 2, ARDOUR.RouteGroup(), 1, 'Bajo_Quinto', -1, ARDOUR.TrackMode.Normal, true)
local instrument = s:route_by_name('Bajo_Quinto'):to_track()
-- ACE EQ inicial: índices contrastados con a-eq.ttl instalado.
local eq = ARDOUR.LuaAPI.new_plugin(s, 'urn:ardour:a-eq', ARDOUR.PluginType.LV2, '')
assert(not eq:isnil(), 'ACE EQ no está disponible; no se creó la cadena solicitada')
instrument:add_processor_by_index(eq, 0, nil, true)
local values = {70, -2, 300, -1.5, 1.2000000476837158, 1000, 0, 1,
                1800, 1.5, 1.2000000476837158, 6000, 0, 1, 7500, -1, -1,
                1, 1, 1, 1, 1, 1, 1}
for index, value in ipairs(values) do
    assert(ARDOUR.LuaAPI.set_processor_param(eq, index - 1, value), 'No se pudo configurar ACE EQ')
end
eq:activate()
instrument:monitoring_control():set_value(ARDOUR.MonitorChoice.MonitorDisk, PBD.GroupControlDisposition.NoGroup)
ARDOUR.LuaAPI.usleep(200000)
assert(instrument:monitoring_control():get_value() == ARDOUR.MonitorChoice.MonitorDisk, 'No se activó Monitorizar disco')
s:new_audio_track(1, 2, ARDOUR.RouteGroup(), 1, 'Microfono', -1, ARDOUR.TrackMode.Normal, true)
local mic = s:route_by_name('Microfono'):to_track()
mic:monitoring_control():set_value(ARDOUR.MonitorChoice.MonitorDisk, PBD.GroupControlDisposition.NoGroup)
mic:gain_control():set_value(0, PBD.GroupControlDisposition.NoGroup)
ARDOUR.LuaAPI.usleep(200000)
assert(mic:monitoring_control():get_value() == ARDOUR.MonitorChoice.MonitorDisk, 'Monitorización de micrófono incorrecta')
assert(mic:gain_control():get_value() == 0, 'No se bajó el fader del micrófono')
-- Voz comparte la entrada física del micro; playlist y mezcla independientes.
for _, name in ipairs({'Voz', 'Voz_Segunda'}) do
    s:new_audio_track(1, 2, ARDOUR.RouteGroup(), 1, name, -1, ARDOUR.TrackMode.Normal, true)
    local voice = s:route_by_name(name):to_track()
    add_vocal_eq(s, voice, name == 'Voz_Segunda')
    voice:monitoring_control():set_value(ARDOUR.MonitorChoice.MonitorDisk, PBD.GroupControlDisposition.NoGroup)
    voice:gain_control():set_value(10^(-12/20), PBD.GroupControlDisposition.NoGroup)
    ARDOUR.LuaAPI.usleep(200000)
    assert(voice:monitoring_control():get_value() == ARDOUR.MonitorChoice.MonitorDisk, 'Monitorización de voz incorrecta')
    assert(math.abs(voice:gain_control():get_value() - 10^(-12/20)) < 0.00001, 'Fader de voz incorrecto')
end
-- Paleta fija RGBA mediante PresentationInfo (API oficial de Ardour).
local colors = {
    Cancion_Original = 0x6299cfff,
    Bajo_Quinto = 0xe3ad62ff,
    Microfono = 0x65b8a6ff,
    Voz = 0xa58bd4ff,
    Voz_Segunda = 0xc49acaff,
    Master = 0x899aaeff,
}
for name, color in pairs(colors) do
    s:route_by_name(name):presentation_info_ptr():set_color(color)
end
s:save_state('')
close_session()
quit()
