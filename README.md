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

Copiar `config/routing.example.json` a `config/routing.json`. El backend principal es
`ALSA`; `device` debe coincidir exactamente con el nombre que muestra Ardour para la
misma interfaz de entrada y salida. Confirmar físicamente qué `system:capture_N`
recibe el instrumento y qué dos `system:playback_N` alimentan los auriculares.
Los números del ejemplo son ilustrativos, no una detección del equipo.

La configuración privada se excluye de Git; puede seleccionarse con
`STUDIO_ROUTING_CONFIG`. La CLI lee los ajustes de Ardour 9 en
`${XDG_CONFIG_HOME:-~/.config}/ardour9/config`; `STUDIO_ARDOUR_CONFIG` permite indicar
otro archivo. Las rutas se resuelven desde la instalación, independientemente de PWD;
los proyectos se crean en PWD. No fijar números de tarjeta ALSA que cambian al reconectar.

Las conexiones externas ALSA se guardan con la clave `ALSA;;<device>`, contrastada con
una sesión guardada por Ardour 9 (XML 7003). También se guardan las pistas hacia Master,
Master y metrónomo hacia las salidas elegidas, y la indicación del motor/dispositivo.
Esto no abre ni prueba físicamente la interfaz durante la creación.

Para volver a JACK/PipeWire usar una configuración separada con `backend: "JACK"`,
alias de puertos de ese motor y, opcionalmente, su perfil de calibración anterior.
Nunca mezclar alias ni compensaciones entre backends.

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

Esta plantilla sustituye el punto de partida genérico de −6 dB del acompañamiento. No contiene perfil de exportación nuevo ni corrección audiovisual. En ALSA, Ardour gestiona la compensación de latencia y la CLI consulta sus ajustes guardados; ver la sección de calibración. No modifica sesiones existentes.

Verificación de la migración ALSA: 9 pruebas aprobadas, incluida creación real de sesiones con las utilidades Ardour 9, audio sintético mono/estéreo, rutas Unicode, conservación del audio, no sobrescritura, EQ, Monitorizar disco y conexiones al Master. Se comprobaron conexiones ALSA, compatibilidad JACK y rechazo de backend, dispositivo, frecuencia o perfiles mezclados incompatibles. En ALSA no se ejecutan comandos PipeWire ni se escriben preferencias. No se realizó una nueva medición física, prueba de XRUNs ni exportación audiovisual.

## ALSA, monitorización y calibración integrada

1. Conectar instrumento y auriculares a la misma interfaz. Activar INST cuando
   corresponda y ajustar ganancia física sin clipping.
2. En Configuración de audio/MIDI de Ardour elegir **ALSA** y la misma interfaz de
   entrada y salida, a **48000 Hz**. Conservar el buffer estable de la configuración
   actual; no imponer el de una plantilla nueva a una sesión existente.
3. Conectar la entrada física del instrumento a la pista mono; las dos pistas al
   Master y Master a L/R de la interfaz. La referencia no lleva entradas físicas.
4. Para grabar, **Direct Monitor encendido** en la interfaz y **Monitorizar disco**
   en la pista del instrumento. Así se escucha la entrada por hardware y la canción
   desde Ardour. La escucha directa es seca: ACE EQ se oye al reproducir la toma.
5. Armar solo la pista del instrumento y activar grabación y reproducción. Verificar
   señal, ausencia de duplicación y una toma corta antes de grabar la interpretación.

`studio calibration` muestra la configuración ALSA **guardada** de Ardour, incluidas
sus latencias de entrada y salida. `studio calibration --apply` en ALSA hace la misma
comprobación de solo lectura: no escribe preferencias ni aplica offsets. No es una
medición, ni certifica que el motor activo o el hardware coincidan con el archivo.
`studio new` y `studio finish` comprueban esa configuración antes de crear sesiones:
requieren ALSA activo guardado, misma interfaz y 48 kHz. Guardar y cerrar Ardour antes
de ejecutar la CLI. No se llama a `pw-cli`, `pw-dump` ni `pw-metadata` en este flujo.

### Medir desde Ardour

Cambiar a ALSA no mide automáticamente la latencia. Permite utilizar el procedimiento
integrado de Ardour, que necesita una conexión física de retorno:

1. Guardar la sesión musical y abrir una sesión independiente de prueba sin plugins.
2. Anotar dispositivo, frecuencia, buffer, períodos y latencias actuales.
3. Desconectar el instrumento; conectar una salida LINE a una entrada LINE con cable.
   Apagar phantom y **Direct Monitor**, usar niveles bajos y desconectar la salida
   de la pista de retorno para evitar realimentación. No usar la entrada de micrófono.
4. En Configuración de audio/MIDI, usar la calibración de **audio** de Ardour y elegir
   los puertos del cable de retorno. Aplicar el resultado allí cuando la medición sea
   estable. No copiar el offset de PipeWire ni sumarlo a las latencias de ALSA.
5. Verificar con una grabación de pulsos en la sesión de prueba. Si cambian dispositivo,
   ruta, frecuencia o buffer, volver a comprobar. Un número guardado no demuestra que
   esta verificación se haya realizado.
6. Retirar el cable, reconectar instrumento, restaurar INST y **Direct Monitor**,
   mantener Monitorizar disco y comprobar escucha/grabación musical.

Ardour conserva sus ajustes por motor/dispositivo. La CLI no los sobrescribe ni ajusta
servicios. Para deshacer, restaurar en Ardour los valores anotados o una copia previa
con Ardour cerrado. La compensación afecta nuevas capturas; no desplaza tomas existentes.
La sincronización con cámara requiere sus propias marcas iniciales y finales.

Fuentes: [configuración de audio/MIDI](https://manual.ardour.org/sessions-tracks/sessions/audiomidi-setup/)
y [latencia y compensación](https://manual.ardour.org/synchronization/latency-and-latency-compensation/).

### Compatibilidad anterior con JACK/PipeWire

Con un perfil **JACK explícito**, `studio calibration --apply` mantiene la reaplicación
idempotente de `ProcessLatency`. `new` y `finish` pueden preparar temporalmente frecuencia,
buffer y compensación de ese perfil; afecta al motor compartido, por lo que no se debe
usar mientras otra sesión esté grabando. Los campos heredados son `samples`, `sample_rate`,
`buffer_samples`, `input_alias` y `node_match`. Solo usar un perfil físicamente validado
para esa identidad y ruta. No se reutiliza en ALSA: el cargador rechaza esa mezcla.
Conservar los perfiles y mediciones anteriores en respaldos privados para una reversión.

## Migración de proyectos existentes

El cambio de backend no requiere mover medios, tomas ni exportaciones. `new` y `finish`
no migran sesiones existentes. Revisar su ruteo en Ardour y conservar los niveles,
plugins, posiciones, rangos y destinos de exportación que ya tengan. Antes de editar,
guardar, cerrar Ardour y respaldar. La documentación local debe reflejar el backend
actual; los logs y respaldos antiguos son evidencia histórica y no se reescriben.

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

## Estado de niveles de captura — revisión del 7 de diciembre de 2026

Se revisaron los archivos originales de las dos tomas de prueba más recientes y el
ruteo de la sesión guardada. La última toma tiene margen adecuado para capturar el
instrumento dentro del objetivo orientativo de picos entre −12 y −6 dBFS, sin alcanzar
el techo digital. **Conservar la ganancia física actual y los ajustes de la sesión**;
no se justifica normalizar, limitar ni cambiar EQ o faders por esta revisión.

La medición se realizó sobre la captura seca con FFmpeg `astats` y `ebur128=peak=true`,
no sobre el medidor posterior al fader. El RMS global incluye pausas y los LUFS de una
pista aislada no son un objetivo de masterización. El fader cambia la reproducción,
no corrige una entrada analógica saturada. Confirmar el margen con los rasgueos más
fuertes de cada interpretación; el volumen de auriculares se ajusta por separado.

Se confirmó en el archivo guardado el ruteo ALSA de entrada y salida y Monitorizar
disco. No se modificaron medios, tomas, niveles, plugins, posición ni plantilla.
Las mediciones, identidad de tomas y huellas de archivos se conservan exclusivamente
en `private/capture-review-*/` junto al respaldo de esta documentación.

Estado: **niveles de captura adecuados en la toma analizada**. No equivale a certificar
la mezcla exportada, la ausencia de distorsión analógica por escucha, XRUNs, calibración
o sincronía audiovisual; esos aspectos no se verificaron en esta revisión.
