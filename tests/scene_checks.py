"""Escenas persistidas: balance, retorno y exclusión vocal en todos los perfiles."""
def assert_mixer_scenes(case, tree):
    scenes = {x.get('index'): x for x in tree.findall('./MixerScenes/MixerScene')}
    case.assertEqual({i: s.get('name') for i, s in scenes.items()},
                     {'0': 'GRABAR', '1': 'EXPORTAR REEL'})
    values = {i: {c.get('id'): float(c.get('value')) for c in s.findall('ControlValue')}
              for i, s in scenes.items()}
    for route in tree.findall('./Routes/Route'):
        name = route.get('name')
        for kind in ('amp', 'trim'):
            control = route.find(f"Processor[@type='{kind}']/Controllable")
            for i in ('0', '1'):
                case.assertAlmostEqual(values[i][control.get('id')], float(control.get('value')), places=6)
        for key in ('mute', 'solo', 'rec-enable', 'monitor'):
            control = route.find(f"Controllable[@name='{key}']")
            if control is None:
                continue
            case.assertAlmostEqual(values['0'][control.get('id')], float(control.get('value')), places=6)
            expected = 2 if key == 'monitor' else int(key == 'mute' and name in ('Voz', 'Voz_Segunda'))
            case.assertEqual(values['1'][control.get('id')], expected)
