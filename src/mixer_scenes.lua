-- Solo para sesiones nuevas o copias independientes. Nunca ejecutar sobre una abierta.
-- "current" conserva el balance del perfil; "integrated" requiere elección explícita.
local mode = arg[3] or 'current'
assert(mode == 'current' or mode == 'integrated', 'Balance de escena desconocido')
local s = load_session(arg[1], arg[2])
assert(s, 'No se pudo cargar la sesión')
assert(not s:nth_mixer_scene_valid(0) and not s:nth_mixer_scene_valid(1),
       'Las escenas 1 o 2 ya existen; no se sobrescriben')
local disp = PBD.GroupControlDisposition.NoGroup
local included = {Master=true, Cancion_Original=true, Bajo_Quinto=true, Microfono=true}
for name, _ in pairs(included) do
    assert(not s:route_by_name(name):isnil(), 'Falta una pista requerida: ' .. name)
end

local changes = {}
local function plan(control, value)
    assert(not control:isnil(), 'Control no disponible')
    assert(control:automation_state() == ARDOUR.AutoState.Off,
           'Automatización activa: preparar las escenas manualmente en Ardour')
    changes[#changes+1] = {control=control, before=control:get_value(), after=value}
end
for route in s:get_routes():iter() do
    plan(route:solo_control(), 0)
    plan(route:mute_control(), included[route:name()] and 0 or 1)
    local track = route:to_track()
    if not track:isnil() then
        plan(track:rec_enable_control(), 0)
        plan(track:monitoring_control(), ARDOUR.MonitorChoice.MonitorDisk)
    end
end
if mode == 'integrated' then
    plan(s:route_by_name('Cancion_Original'):gain_control(), 0.024083376568385072)
    plan(s:route_by_name('Bajo_Quinto'):gain_control(), 1)
    plan(s:route_by_name('Microfono'):gain_control(), 10^(-3/20))
    plan(s:route_by_name('Master'):gain_control(), 1)
    plan(s:route_by_name('Master'):trim_control(), 10^(11/20))
end
-- Guardar primero la escucha actual. No armar pistas automáticamente.
s:store_nth_mixer_scene(0)
s:nth_mixer_scene(0, false):set_name('GRABAR')
for _, change in ipairs(changes) do
    change.control:set_value(change.after, disp)
end
ARDOUR.LuaAPI.usleep(200000)
for _, change in ipairs(changes) do
    assert(math.abs(change.control:get_value() - change.after) < 0.00001,
           'No se pudo establecer un control para exportar')
end
s:store_nth_mixer_scene(1)
s:nth_mixer_scene(1, false):set_name('EXPORTAR REEL')
-- Restaurar solo lo cambiado: no reaplicar plugins ni modificar automatización.
for _, change in ipairs(changes) do
    change.control:set_value(change.before, disp)
end
ARDOUR.LuaAPI.usleep(200000)
for _, change in ipairs(changes) do
    assert(math.abs(change.control:get_value() - change.before) < 0.00001,
           'No se pudo recuperar el estado inicial')
end
s:save_state('')
assert(s:nth_mixer_scene_valid(0) and s:nth_mixer_scene_valid(1))
print('STUDIO_SCENES_OK')
close_session()
quit()
