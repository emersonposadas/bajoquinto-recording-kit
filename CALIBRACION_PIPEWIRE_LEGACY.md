# Referencia histórica — no ejecutar en ALSA

## Calibración local de grabación

`studio calibration` comprueba el perfil privado y la compensación activa de PipeWire.
`studio calibration --apply` reaplica su valor absoluto; repetirlo no suma compensaciones.
`studio new` y `studio finish` preparan automáticamente la frecuencia, el buffer y la
compensación del perfil privado antes de crear la sesión. No necesitas ejecutar un comando
adicional al crear un proyecto. Conecta la interfaz antes de usar `studio new`.
Si la interfaz no está disponible o no se puede verificar la compensación, se detienen
con un error y conservan el audio preparado; `studio finish` permite continuar después.
Una configuración sin perfil de calibración sigue admitiendo creación portable, con aviso
explícito de que no se ha verificado compensación.

La preparación ajusta los valores temporales de PipeWire para todas las aplicaciones:
no ejecutar mientras grabas en otra sesión. No instala servicios ni modifica sesiones
abiertas. Si una aplicación falla al aceptar el ajuste, intenta restaurar los valores previos.

El perfil se guarda en `config/routing.json`, dentro de `calibration`: `samples`,
`sample_rate`, `buffer_samples`, `input_alias` y `node_match` (propiedades reales del
nodo de captura). Los valores medidos y la identidad del hardware permanecen privados.
La compensación pertenece al motor de audio, no al archivo de sesión: después de reiniciar
PipeWire o reconectar la interfaz, `studio new` lo prepara automáticamente para el siguiente proyecto.
Para reabrir una sesión existente, usar `studio calibration --apply` con frecuencia y buffer coincidentes. La persistencia
es del perfil; no hay servicio de reaplicación al arrancar. Si cambia el dispositivo,
la ruta, la frecuencia o el buffer, repetir la medición. La comprobación no mide de nuevo
la latencia ni garantiza ausencia de XRUNs.

### Medición y ajuste manual

1. Guardar la sesión musical y usar una sesión independiente de prueba, sin plugins.
2. Anotar backend, frecuencia, buffer, entrada, salida y compensaciones existentes.
   En ALSA directo usar la calibración de latencia de Ardour si está disponible;
   este comando solo actúa sobre PipeWire. No trasladar offsets entre backends.
3. Con reproducción detenida, conectar salida LINE a entrada LINE. Apagar phantom y
   Direct Monitor, bajar niveles y desconectar la salida de la pista que graba el retorno.
   Así se evita realimentación. El instrumento permanece desconectado durante la prueba.
4. Reproducir pulsos separados y grabar el retorno por la entrada física elegida.
   Mantener niveles sin saturación. Comparar varios transitorios en una regla de muestras,
   contando también posición de región y recorte inicial. No mover la toma para medir.
5. Calcular residual = muestra grabada − muestra de referencia: positivo significa
   que la grabación llegó tarde. Milisegundos = muestras × 1000 / frecuencia.
   Si los residuos varían, resolver la inestabilidad antes de aplicar un offset fijo.
6. Con esta ruta PipeWire previamente comprobada, el candidato es compensación actual
   más residual; no dividir arbitrariamente entre dos. Guardar copia del perfil y probar
   el candidato mediante `pw-cli set-param ID ProcessLatency '{ quantum = 0 rate = N ns = 0 }'`.
   Obtener el ID vigente con `pw-dump`, nunca reutilizar un número de otra conexión.
   `N` es el valor absoluto en muestras, no milisegundos. Examinar antes y después con
   `pw-cli enum-params ID ProcessLatency`. No sumar además el mismo offset en Ardour.
   Si resulta negativo, revisar la compensación existente y la ruta; la herramienta
   rechaza perfiles negativos. No inventar una compensación de salida alternativa.
7. Grabar otra pasada: comprobar que todos los pulsos quedan alineados. Solo entonces
   guardar el valor validado en el perfil local. La CLI rechaza reemplazar una compensación
   distinta de cero y distinta del perfil: cualquier cambio de prueba debe ser explícito.
8. Detener, quitar el cable de prueba y reconectar instrumento. Restaurar INST si corresponde,
   Direct Monitor y escucha de disco sin duplicación. Ajustar ganancia y verificar una toma
   musical. La sincronía con cámara requiere sus propias marcas iniciales y finales.

Para deshacer una prueba, restituir los valores exactos de ProcessLatency anotados antes
(y el perfil respaldado). Usar cero solo si ese era el estado previo. No mover tomas ya
corregidas: la compensación afecta nuevas capturas, no repara grabaciones anteriores.

Validación del código: pruebas de reaplicación idempotente y rechazo de frecuencia u
otra compensación incompatible. La evidencia física se conserva fuera de Git.

