# Calibración JACK/PipeWire legacy — no ejecutar en ALSA

El flujo vigente es **ALSA directo con calibración nativa de Ardour**: `studio calibration` solo lee ajustes guardados y `--apply` falla sin escribir. No ejecutar comandos PipeWire ni trasladar offsets a ALSA. Véanse [README](README.md#configuración-y-calibración) y [AGENTS](AGENTS.md).

## Comportamiento actual de la alternativa legacy

Solo para `backend: "JACK"` explícito sobre una ruta PipeWire previamente comprobada:

- `studio calibration` verifica el perfil privado y ProcessLatency; `studio calibration --apply` reaplica su valor **absoluto**, idempotente. No mide de nuevo la latencia ni garantiza ausencia de XRUNs.
- **new/finish ya no reaplican ni fuerzan frecuencia/buffer/compensación.** Si hay perfil, exigen que coincida y esté activo; sin él admiten creación con aviso de compensación no verificada. La antigua preparación automática queda sustituida por este comportamiento.
- `config/routing.json`, bloque `calibration`: `samples`, `sample_rate`, `buffer_samples`, `input_alias`, `node_match`. Guardar medición e identidad de hardware fuera de Git. La entrada debe corresponder al nodo real; identificación única, nunca ID numérico persistente.
- Se rechazan frecuencia/buffer incompatibles, compensación negativa u otra compensación activa distinta de cero y del perfil. Ante fallo de aplicación se intenta restaurar el valor anterior. No reemplazar offsets ajenos silenciosamente.
- El perfil persiste, la compensación pertenece al motor; no hay servicio al arrancar. Tras reinicio/reconexión verificar y, si procede, reaplicar explícitamente con ruta/frecuencia/buffer coincidentes antes de grabar. Repetir medición al cambiarlos. Los ajustes del motor pueden afectar otras aplicaciones: no hacer pruebas durante otra grabación.

## Medición manual, solo con ruta y cambios autorizados

1. Guardar sesión musical y usar otra independiente sin plugins; anotar backend, frecuencia, buffer, puertos y compensaciones existentes. Las conexiones físicas las realiza el usuario.
2. Transporte detenido: salida **LINE → entrada LINE**, phantom/Direct Monitor apagados y niveles bajos. Desconectar instrumento y la salida de la pista de retorno para evitar realimentación.
3. Reproducir pulsos separados y grabar sin saturación. Comparar varios transitorios en muestras, contando posición de región y recorte inicial, sin mover la toma. `residual = muestra grabada − muestra de referencia`; positivo significa llegada tardía. `ms = muestras × 1000 / frecuencia`. Si varía, resolver inestabilidad antes de aplicar offset fijo.
4. Para esta ruta legacy comprobada, candidato = compensación actual + residual; no dividir arbitrariamente entre dos. Respaldar perfil. Obtener ID vigente con `pw-dump`, inspeccionar antes/después con `pw-cli enum-params ID ProcessLatency` y probar explícitamente `pw-cli set-param ID ProcessLatency '{ quantum = 0 rate = N ns = 0 }'`. Sustituir ID/N por datos verificados: N es valor **absoluto en muestras**, no ms. No sumar el mismo offset en Ardour. Si resulta negativo, revisar ruta/compensación; no inventar compensación de salida.
5. Grabar otra pasada y comprobar todos los pulsos antes de guardar el valor validado en el perfil. Una compensación de prueba distinta requiere ajuste explícito: la CLI no la reemplaza automáticamente.
6. Detener, retirar cable de retorno y reconectar instrumento; restaurar INST cuando corresponda, Direct Monitor y MonitorDisk sin duplicación. Ajustar ganancia y comprobar una toma musical. El video requiere sus propias marcas iniciales/finales.

**Recuperación:** restituir los valores exactos de ProcessLatency anotados y el perfil respaldado; cero solo si era el estado previo. No mover tomas ya corregidas: la compensación afecta capturas nuevas, no repara grabaciones anteriores. No modificar servicios ni persistencia del sistema.

Pruebas de código: reaplicación idempotente, rechazo de frecuencia/compensación incompatible y aislamiento ALSA incluidos en la regresión indicada en README. La evidencia física permanece privada; estos ensayos no certifican una calibración actual.
