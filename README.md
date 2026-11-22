# BajoQuintoStudio

Automatización local para preparar grabaciones de bajo quinto en Ardour.

## Uso

Con `studio` en PATH, desde el directorio donde quieras crear el proyecto:

```bash
studio new 'URL_AUTORIZADA' --name 'Mi canción'
studio new '/ruta/al/audio.wav' --name 'Prueba local'
studio finish '/ruta/al/proyecto'
```

`new` rechaza destinos existentes y conserva la fuente. Prepara WAV float de 32 bits a 48 kHz y crea una sesión nueva con dos pistas y Master. Importa el acompañamiento a 5 s con fader −6 dB, sin efectos. El instrumento incluye ACE EQ y monitorización por software; evitar doble escucha con Direct Monitor. `finish` completa una carpeta preparada solo si no existe `session/`. No sobrescribir grabaciones originales.

Requiere Python 3, FFmpeg/ffprobe, yt-dlp y las utilidades Ardour 9 `ardour9-new_session` y `ardour9-lua`, además de ACE EQ. La importación admite XML 7003. Comprobar compatibilidad en el entorno de destino.

Las descargas deben estar autorizadas. Se usan cookies de Firefox por defecto; opciones: `--cookies-from-browser PERFIL` o `--no-cookies`. Se conserva `--remote-components ejs:npm`. No se registran cookies ni salida de yt-dlp.

## Configuración privada

Copiar `config/routing.example.json` a `config/routing.json` y escribir el nombre real del puerto de instrumento JACK/PipeWire. Este archivo se excluye de Git. También se puede seleccionar un archivo privado con `STUDIO_ROUTING_CONFIG`. Confirmar señal y salidas en Ardour antes de grabar; guardar un nombre de puerto no verifica hardware ni latencia.

No publicar contexto personal, inventarios del equipo, sesiones, medios, informes, logs ni respaldos. Mantenerlos fuera del repositorio o en `private/`. Los patrones de exclusión no eliminan datos ya publicados.

## Verificación y límites

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas de integración requieren las dependencias de audio y Ardour. No certifican escucha, calibración, XRUNs ni sincronía visual. Los comandos de diagnóstico, validación y sincronización descritos en AGENTS.md siguen pendientes. No se automatiza la publicación en Instagram.
