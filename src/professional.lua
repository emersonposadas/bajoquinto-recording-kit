-- Solo sobre la sesión nueva. professional: extras en bypass; featured: combinación aprobada.
local s = load_session(arg[1], arg[2])
assert(s, 'No se pudo cargar la sesión nueva')
local function add(route, uri, values, index)
    local p = ARDOUR.LuaAPI.new_plugin(s, uri, ARDOUR.PluginType.LV2, '')
    assert(not p:isnil(), 'Plugin requerido no disponible: ' .. uri)
    route:add_processor_by_index(p, index, nil, true)
    local plug = p:to_insert():plugin(0)
    local n = 0
    local found = {}
    for j = 0, plug:parameter_count() - 1 do
        if plug:parameter_is_control(j) then
            local label = plug:parameter_label(j)
            if values[label] ~= nil and plug:parameter_is_input(j) then
                assert(ARDOUR.LuaAPI.set_processor_param(p, n, values[label]), 'Parámetro incompatible: ' .. label)
                found[label] = true
            end
            n = n + 1
        end
    end
    for label, _ in pairs(values) do assert(found[label], 'Parámetro ausente: ' .. label) end
    p:deactivate()
    return p
end
local instrument = s:route_by_name('Bajo_Quinto')
-- Conservar EQ A activa; para comparar B, desactivar A y activar B + HPF.
local hp = add(instrument, 'http://gareus.org/oss/lv2/fil4#mono', {Highpass=1, ['Highpass Frequency']=35, ['Highpass Resonance']=0.7}, 1)
local eq_b = add(instrument, 'urn:ardour:a-eq', {
    ['Frequency L']=70, ['Gain L']=-1, ['Frequency 1']=300, ['Gain 1']=-1.5, ['Bandwidth 1']=1.2,
    ['Frequency 2']=1800, ['Gain 2']=1.5, ['Bandwidth 2']=1.2,
    ['Frequency 3']=3500, ['Gain 3']=1, ['Frequency 4']=6000, ['Gain 4']=0.5,
    ['Frequency H']=7500, ['Gain H']=-1, ['Master Gain']=0}, 2)
local comp = add(instrument, 'urn:ardour:a-comp', {Attack=25, Release=100, Knee=4, Ratio=2, Makeup=0}, 3)
-- Threshold conserva el predeterminado del plugin; requiere ajuste con interpretación real.
add(s:route_by_name('Cancion_Original'), 'urn:ardour:a-eq', {
    ['Frequency 2']=1800, ['Gain 2']=-1.5, ['Frequency 3']=3500, ['Gain 3']=-1}, 0)
local limiter = add(s:route_by_name('Master'), 'http://lsp-plug.in/plugins/lv2/limiter_stereo', {
    ['Input gain']=1, ['Output gain']=1, ['Threshold']=10^(-1/20),
    ['Gain boost']=0, ['Automatic level regulation']=0, Oversampling=22, Dithering=0}, 0)
-- Inserto estéreo al final de la cadena; la captura sigue siendo mono y seca.
-- Niveles early/late son controles independientes, no un wet calibrado del 7 %.
add(instrument, 'urn:dragonfly:room', {['Dry Level']=100, ['Early Level']=3,
    ['Late Level']=4, Predelay=15, Decay=0.7, Size=8}, -1)
if arg[3] == 'featured' then
    -- Combinación aprobada por escucha. No copiar automatización ni tomas.
    -- Bypass interno conservado explícitamente: el indicador externo no basta.
    local eq_a = instrument:nth_plugin(0)
    assert(ARDOUR.LuaAPI.set_processor_param(eq_a, 23, 0))
    assert(ARDOUR.LuaAPI.set_processor_param(hp, 0, 0)) -- Enable, primer control x42
    hp:activate()
    eq_b:activate()
    comp:activate() -- threshold inicial 0 dB; no forzar reducción
    assert(ARDOUR.LuaAPI.set_processor_param(limiter, 5, 3.1621682643890381))
    limiter:activate()
    s:route_by_name('Cancion_Original'):gain_control():set_value(0.085912622511386871, PBD.GroupControlDisposition.NoGroup)
end
s:save_state('')
print('STUDIO_PROFESSIONAL_OK')
close_session()
quit()
