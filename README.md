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

Esta plantilla sustituye el punto de partida genérico de −6 dB del acompañamiento. No contiene perfil de exportación nuevo, compensación de latencia ni corrección audiovisual: esas verificaciones siguen siendo independientes. No modifica sesiones existentes.

Verificación de esta implementación: pasaron las pruebas de integración con fuentes sintéticas mono a 44,1 kHz y estéreo a 48 kHz, nombres Unicode, conservación del audio, ausencia de sobrescritura, EQ, monitorización de disco y conexiones exclusivas al Master con salida L/R. No se realizó una nueva prueba física de grabación ni de exportación audiovisual.
