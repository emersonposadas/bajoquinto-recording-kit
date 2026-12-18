"""Comprobar el estado realmente guardado por Ardour, no solo el script Lua."""
def assert_vocal_eq(case, route, second):
    plugins = route.findall("Processor[@type='lv2']")
    case.assertEqual(len(plugins), 1)
    eq = plugins[0]
    case.assertEqual(eq.get('unique-id'), 'urn:ardour:a-eq')
    case.assertEqual(eq.get('active'), '1')
    ports = {p.get('symbol'): float(p.get('value')) for p in eq.findall('lv2/Port')}
    expected = dict(freql=160, gl=0, freq1=350 if second else 500, g1=-1.5, bw1=1.2,
                    freq2=600 if second else 1000, g2=-1 if second else 0, bw2=1,
                    freq3=2500, g3=0.5 if second else 1, bw3=1,
                    freq4=6000, g4=0, bw4=1, freqh=9000, gh=0, master=0,
                    filtogl=1, filtog1=1, filtog2=1, filtog3=1, filtog4=1, filtogh=1, enable=1)
    case.assertEqual(set(ports), set(expected))
    for key, value in expected.items():
        case.assertAlmostEqual(ports[key], value, places=5, msg=key)
    processors = route.findall('Processor')
    case.assertLess(processors.index(eq), processors.index(route.find("Processor[@type='amp']")))
    for auto in eq.findall('.//AutomationList'):
        case.assertEqual(auto.get('state'), 'Off')
        case.assertFalse((auto.findtext('events') or '').strip())
