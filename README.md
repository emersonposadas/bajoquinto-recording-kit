# BajoQuintoStudio

Automatización local para preparar grabaciones de bajo quinto en Ardour.

## Uso

Con `studio` en PATH, desde el directorio donde quieras crear el proyecto:

```bash
studio new 'URL_AUTORIZADA' --name 'Mi canción'
studio new '/ruta/al/audio.wav' --name 'Prueba local'
studio finish '/ruta/al/proyecto'
```

`new` rechaza destinos existentes y conserva la fuente. Prepara WAV float de 32 bits a 48 kHz y crea una sesión nueva con dos pistas y Master. Importa el acompañamiento a 5 s con fader −12,10 dB, sin efectos. El instrumento incluye ACE EQ y monitorización de disco; activar Direct Monitor físicamente para escuchar el instrumento al grabar. `finish` completa una carpeta preparada solo si no existe `session/`. No sobrescribir grabaciones originales.

Requiere Python 3, FFmpeg/ffprobe, yt-dlp y las utilidades Ardour 9 `ardour9-new_session` y `ardour9-lua`, además de ACE EQ. La importación admite XML 7003. Comprobar compatibilidad en el entorno de destino.

Las descargas deben estar autorizadas. Se usan cookies de Firefox por defecto; opciones: `--cookies-from-browser PERFIL` o `--no-cookies`. Se conserva `--remote-components ejs:npm`. No se registran cookies ni salida de yt-dlp.

## Configuración privada

Copiar `config/routing.example.json` a `config/routing.json` y escribir el nombre real del puerto de instrumento JACK/PipeWire y las dos salidas físicas L/R en `master_outputs`. Este archivo se excluye de Git. También se puede seleccionar un archivo privado con `STUDIO_ROUTING_CONFIG`. Confirmar señal y salidas en Ardour antes de grabar; guardar un nombre de puerto no verifica hardware ni latencia.

No publicar contexto personal, inventarios del equipo, sesiones, medios, informes, logs ni respaldos. Mantenerlos fuera del repositorio o en `private/`. Los patrones de exclusión no eliminan datos ya publicados.

## Verificación y límites

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas de integración requieren las dependencias de audio y Ardour. No certifican escucha, calibración, XRUNs ni sincronía visual. Los comandos de diagnóstico, validación y sincronización descritos en AGENTS.md siguen pendientes. No se automatiza la publicación en Instagram.

## Plantilla básica de `studio new`

La plantilla se genera mediante los scripts Lua y el ruteo de la sesión nueva; no copia una sesión grabada. También se aplica con `studio finish`.

- Dos pistas y Master; playlist del instrumento vacía, sin tomas anteriores.
- Acompañamiento a −12,10 dB, sin efectos, situado a 5 s; se conserva el prerrollo de la herramienta.
- Instrumento mono, centrado, fader 0 dB. ACE EQ activo antes del fader: 70 Hz/−2 dB, 300 Hz/−1,5 dB (ancho 1,2), 1000 Hz/0 dB, 1800 Hz/+1,5 dB (ancho 1,2), 6000 Hz/0 dB, 7500 Hz/−1 dB; ganancia interna −1 dB.
- Ambas pistas salen exclusivamente al Master; Master estéreo a las dos salidas de la configuración privada, sin salidas adicionales al audio integrado.
- Monitorizar disco en el instrumento para escuchar las tomas; escucha de entrada mediante Direct Monitor físico. No cambia preferencias globales ni controles de la interfaz.
- La ganancia analógica y el volumen de auriculares no forman parte de la plantilla. Comprobar picos de entrada entre −12 y −6 dBFS con los rasgueos más fuertes.

Esta plantilla sustituye el punto de partida genérico de −6 dB del acompañamiento. No contiene perfil de exportación nuevo ni corrección audiovisual. La compensación de latencia se reaplica por separado desde el perfil privado, según la sección de calibración. No modifica sesiones existentes.

Verificación de esta implementación: pasaron las pruebas de integración con fuentes sintéticas mono a 44,1 kHz y estéreo a 48 kHz, nombres Unicode, conservación del audio, ausencia de sobrescritura, EQ, monitorización de disco y conexiones exclusivas al Master con salida L/R. No se realizó una nueva prueba física de grabación ni de exportación audiovisual.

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

## Carpetas de cada proyecto

Las sesiones nuevas usan `export/`, la carpeta predeterminada de Ardour, junto
al archivo `.ardour`. Es una carpeta normal, sin enlaces ni destinos alternativos.

```text
Mi canción/
  source.* o source/       # fuente local o descargada
  backing.wav              # acompañamiento preparado
  format.json              # informe de formato
  preparation.log
  LEEME.txt
  session/
    Mi canción.ardour
    export/                # mezclas exportadas
    interchange/           # medios copiados y tomas
    peaks/, analysis/, plugins/, ...
```

Mover o respaldar toda la carpeta del proyecto. No se centralizan exportaciones ni
medios en la carpeta de instalación de la herramienta. Ardour permite elegir otro
destino manualmente. Las sesiones existentes no se modifican; tampoco se cambian rangos,
formato, normalización ni ajustes de exportación.
