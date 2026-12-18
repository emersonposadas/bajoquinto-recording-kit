-- Punto de partida vocal suave; no certifica el timbre de otras tomas.
-- Se invoca únicamente al crear pistas vacías o en una copia de evaluación.
return function(session, route, second_voice)
    assert(not route:isnil(), 'No se encontró la pista vocal')
    assert(route:nth_plugin(0):isnil(), 'La pista vocal ya tiene plugins; no duplicar EQ')
    local eq = ARDOUR.LuaAPI.new_plugin(session, 'urn:ardour:a-eq', ARDOUR.PluginType.LV2, '')
    assert(not eq:isnil(), 'ACE EQ vocal no disponible')
    route:add_processor_by_index(eq, 0, nil, true)
    -- Controles contrastados con a-eq.ttl. Bandwidth es ancho ACE, no Q.
    local values = {
        ['Frequency L']=160, ['Gain L']=0,
        ['Frequency 1']=second_voice and 350 or 500, ['Gain 1']=-1.5, ['Bandwidth 1']=1.2,
        ['Frequency 2']=second_voice and 600 or 1000, ['Gain 2']=second_voice and -1 or 0, ['Bandwidth 2']=1,
        ['Frequency 3']=2500, ['Gain 3']=second_voice and 0.5 or 1, ['Bandwidth 3']=1,
        ['Frequency 4']=6000, ['Gain 4']=0, ['Bandwidth 4']=1,
        ['Frequency H']=9000, ['Gain H']=0, ['Master Gain']=0,
        ['Filter L']=1, ['Filter 1']=1, ['Filter 2']=1,
        ['Filter 3']=1, ['Filter 4']=1, ['Filter H']=1, Enable=1
    }
    local plugin = eq:to_insert():plugin(0)
    local index, found = 0, {}
    for j = 0, plugin:parameter_count() - 1 do
        if plugin:parameter_is_control(j) then
            local label = plugin:parameter_label(j)
            if plugin:parameter_is_input(j) and values[label] ~= nil then
                assert(ARDOUR.LuaAPI.set_processor_param(eq, index, values[label]), 'Control vocal incompatible: ' .. label)
                found[label] = true
            end
            index = index + 1
        end
    end
    for label, _ in pairs(values) do assert(found[label], 'Control vocal ausente: ' .. label) end
    eq:activate()
    return eq
end
