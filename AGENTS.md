# BajoQuintoStudio — Contexto e instrucciones para Codex

## 1. Objetivo
Crear una capa local, sencilla y reproducible de automatización sobre Ardour para grabar bajo quinto sobre canciones norteñas, exportar una mezcla WAV y sincronizarla con un video de la misma interpretación en Instagram Edits. Priorizar estabilidad, fidelidad, sincronización y facilidad de uso sobre funcionalidades adicionales.

## 2. Entorno y privacidad
Detectar el entorno antes de actuar; no publicar inventarios del equipo, rutas personales, nombres de sesiones ni resultados privados de auditoría. Guardar contexto específico fuera de Git. Usar español para documentación y mensajes.

Preservar sesiones existentes, sus medios, pistas, efectos, niveles y posiciones. No imponerles los valores de una plantilla nueva. Consultar el contexto privado antes de modificarlas y validar cualquier alternativa en una copia independiente.

## 3. Principios obligatorios
- No asumir versiones, rutas, nombres de puertos, identificadores LV2, opciones XML ni capacidades de hardware. Inspeccionar la instalación real y consultar documentación correspondiente cuando sea necesario.
- Preferir API Lua y utilidades oficiales de Ardour, incluyendo herramientas de sesión/importación si están disponibles. Verificar interfaces con ayuda local y pruebas; editar XML solo como último recurso, usando una sesión válida generada por la versión instalada.
- No escribir preferencias ni sesiones mientras Ardour tenga esos archivos abiertos. Hacer copias de seguridad fechadas, escrituras atómicas cuando proceda y validar antes de reemplazar archivos. Nunca sobrescribir grabaciones originales.
- No ejecutar como root ni instalar paquetes, cambiar servicios, permisos, kernel o ajustes energéticos persistentes sin autorización explícita. Mostrar plan, cambios y recuperación. Evitar optimizaciones de sistema innecesarias.
- Scripts idempotentes, rutas con espacios y Unicode soportadas, argumentos tratados como datos (sin eval ni interpolación de shell insegura), errores claros, dependencias comprobadas y logs locales. No enviar archivos ni credenciales a servicios externos.
- Si una función no es soportada por el entorno, documentar el procedimiento manual; no simular éxito. Separar valores deseados de valores comprobados.
- Descargar únicamente contenido autorizado por el usuario. No automatizar la publicación en Instagram.

## 4. Primera fase: auditoría sin cambios
Identificar sistema, CPU, RAM, disco libre, Ardour y sus utilidades, yt-dlp, FFmpeg, dispositivos ALSA, Scarlett, PipeWire/JACK, permisos de tiempo real y plugins LV2. Localizar preferencias, plantillas y perfiles de exportación reales. Inspeccionar capacidades de frecuencia, buffer, puertos y controles sin interrumpir una sesión activa. Generar un informe con hallazgos, incompatibilidades, acciones propuestas y pasos manuales. Antes de aplicar cambios, presentar el plan y pedir autorización cuando corresponda.

## 5. Flujo de trabajo objetivo
### A. Descargar y preparar acompañamiento
- Para descargas autorizadas, usar `--cookies-from-browser firefox` por defecto; permitir elegir navegador/perfil o `--no-cookies`. No exportar cookies a archivos del proyecto, registrarlas en logs ni versionarlas. El usuario ya utiliza `--remote-components ejs:npm`; conservar esa opción, que permite a yt-dlp obtener componentes JavaScript externos cuando los necesita.
- Seleccionar `bestaudio` con yt-dlp, sin playlists; preservar el flujo comprimido descargado como fuente cuando sea práctico.
- Decodificar una sola vez con FFmpeg a WAV PCM 32-bit float, 48 kHz, canales originales (normalmente estéreo). No normalizar, comprimir, ecualizar ni alterar deliberadamente velocidad o duración. Remuestrear solo si es necesario, con un resampler de buena calidad disponible en la instalación. No confundir WAV con recuperación de calidad perdida por YouTube.
- Ejemplo robusto en dos etapas (adaptar nombres y extensiones al resultado real):
  ```bash
  yt-dlp --ignore-config --cookies-from-browser firefox --remote-components ejs:npm --no-playlist -f bestaudio -o 'source.%(ext)s' -- 'URL'
  ffmpeg -nostdin -n -i 'source.webm' -map 0:a:0 -vn -c:a pcm_f32le -ar 48000 'backing.wav'
  ```
- Verificar con ffprobe: codec, frecuencia, canales, resolución, duración. Analizar pico, RMS, LUFS integrado y true peak con herramientas adecuadas para float (no confiar en volumedetect para detectar picos float superiores a 0 dBFS). Guardar informe JSON o texto; distinguir medición de estimación. No aplicar normalización automática.

### B. Configuración de Ardour y Scarlett
Los valores siguientes son objetivos iniciales para nuevas sesiones. Conservar los ajustes de sesiones existentes hasta validar una mejora reversible.

| Parámetro | Objetivo inicial |
|---|---|
| Backend | ALSA directo si funciona; PipeWire/JACK como alternativa |
| Dispositivo entrada/salida | Misma Scarlett USB, puertos verificados |
| Frecuencia | 48000 Hz |
| Buffer | 256 muestras; 512 si hay XRUNs |
| Periods | 3 solo si está disponible y es estable; si no, valor compatible |
| Formato de captura | WAV 32-bit float o 24-bit PCM |
| Monitorización | Hardware externo / Direct Monitor, sin duplicación por software |
| MIDI | Desactivado si no se necesita y existe opción |
| DSP / disco | Valores predeterminados inicialmente; optimizar solo con evidencia |
| Dominio temporal | Audio Time, si existe |
| Sincronía externa / pull-up/down | Desactivada / ninguna, si existe |

La resolución del archivo float no aumenta la resolución del ADC ni evita clipping analógico. El buffer no modifica la calidad sonora de una captura sin errores. No limitar canales físicos si el controlador requiere una configuración diferente; conectar solo la entrada utilizada a la pista mono.

Latencia: guiar una calibración loopback de Ardour con cable de salida LINE a entrada LINE, phantom apagado, Direct Monitor apagado y niveles bajos, evitando realimentación. No inventar offsets ni aplicar dos veces la compensación. Medir y verificar con una prueba de grabación; repetir al cambiar dispositivo, frecuencia o buffer cuando corresponda. El usuario realiza conexiones físicas.

### C. Plantilla de sesión `BajoQuinto_Norteno`
Crear la plantilla por separado; no convertir una sesión grabada en una plantilla vacía ni imponerle estos nombres, niveles o posiciones.

- Pista estéreo `Cancion_Original`, sin efectos, fader inicial -6 dB, importación copiada al proyecto.
- Pista mono `Bajo_Quinto`, entrada física seleccionada de la Scarlett.
- Master estéreo hacia salidas L/R de Scarlett.
- Canción situada exactamente a 00:00:05 (cinco segundos de prerrollo); preservar su duración y posición. Usar dominio temporal de audio cuando sea compatible. No ajustar al tempo ni cuantizar por defecto.
- Preparar plugins disponibles, inicialmente bypass o con ajustes claramente provisionales. Verificar IDs y parámetros reales; mantener captura seca. Si se usa reverb estéreo, cuidar el enrutamiento o usar bus estéreo.
- Guardar plantilla y perfil de exportación mediante mecanismos compatibles con la versión instalada. Las preferencias globales de hardware son independientes de la plantilla.

### D. Grabación simultánea de audio y video (manual)
1. Afinar el bajo quinto; revisar batería EMG.
2. Conectar por jack a Scarlett, INST inicialmente; probar LINE si satura. Phantom 48 V apagado; AIR apagado inicialmente. Ajustar ganancia físicamente con rasgueos fuertes: picos aproximadamente -12 a -6 dBFS, sin clipping.
3. Auriculares y Direct Monitor activado; evitar doble monitorización. Iniciar cámara y Ardour antes de la canción.
4. Realizar tres golpes secos de púa sobre cuerdas apagadas que se vean en cámara y se registren tanto en la EMG como en el micrófono del teléfono. Comprobar audibilidad en una prueba.
5. Tocar la canción completa durante la misma toma de video. Repetir tres golpes al final, dejando suficiente margen temporal.
6. Detener grabaciones. Conservar archivos originales, marcas y duración; verificar XRUNs, clipping y sincronía del instrumento con el acompañamiento.

Video: vertical 9:16, 1080 x 1920, 30 o 60 FPS según luz y equipo, preferentemente CFR, velocidad 1x, audio de cámara activado. Mantener FPS reales (incluidos 29.97/59.94 si corresponde). No confundir remuestreo de audio con sincronización de relojes independientes.

### E. Mezcla no destructiva
Puntos de partida, nunca aplicar ciegamente:
- HPF 35 Hz, 12 dB/oct si necesario; preservar fundamental grave del bajo quinto (p. ej. La1 = 55 Hz si esa es su afinación).
- EQ paramétrico: 300 Hz, -2 dB, Q 1 solo si hay turbidez; otros cambios según escucha en contexto.
- Compresor: ratio 2:1, attack 20 ms, release 100 ms, knee suave si disponible; ajustar threshold para 2–4 dB de reducción en golpes fuertes, no compresión permanente.
- Reverb sala pequeña: decay ~0.7 s, pre-delay ~15 ms, wet ~7% en inserto; ajustar según canción.
- Panorama centro o 10–20% a un lado; balance por escucha. Acompañamiento -6 dB como inicio, no objetivo obligatorio.
- Evitar procesamiento agresivo del master y cambios de velocidad/tempo/posición. Verificar compensación de plugins. Preservar marcas de sincronización audibles en la exportación destinada a Edits; automatizar bypass en las marcas o exportar referencia seca adicional si necesario.
- Objetivo de true peak <= -1 dBTP; LUFS orientativos -14 a -12, no requisito de Instagram. Ajustar niveles sin destruir dinámica; no forzar sonoridad con limitación agresiva.

### F. Exportar
Validar formato, dither y rango de exportación en el teléfono de destino antes de cambiar un flujo existente.

Perfil `Instagram_Edits`: WAV PCM 24-bit, 48000 Hz, estéreo desde Master L/R. Dither triangular al reducir a entero, si disponible; sin normalización, trim de silencios ni cambios de velocidad. Definir rango explícito desde inicio hasta después de marcas finales y cola necesaria. Exportar `mix_sync.wav` con marcas, y opcionalmente `reference_sync.wav` seco con idéntico origen y rango. Perfil alternativo PCM 16-bit/48 kHz estéreo si el teléfono/Edits no admite el de 24 bits. Validar con ffprobe y medición de true peak/LUFS, duración y clipping. No confundir el archivo con marcas con un máster musical limpio: opcionalmente exportar `mix_master.wav` con rango musical y documentar su offset respecto a `mix_sync.wav`.

### G. Instagram Edits (manual por defecto)
Transferir WAV y video originales sin conversiones innecesarias. Importar ambos, alinear marcas iniciales con audio de cámara o transitorios visibles, verificar marcas finales, silenciar audio de cámara, recortar ambos de manera coordinada y revisar reproducción al inicio, medio y final antes de publicar. Verificar que la versión instalada admite importación y ajuste necesario; no asumir APIs de Edits ni automatización móvil.

## 6. Sincronización audiovisual: diseño técnico
- Offset constante: diferencia inicial; corregir con desplazamiento, no con cambio de velocidad.
- Drift: diferencia entre duraciones de los intervalos entre marcas, causada entre otras cosas por relojes independientes. 48 kHz nominal en ambos dispositivos no garantiza ausencia de deriva.
- Extraer audio de cámara sin modificar el original, respetar timestamps/PTS, start_time y posibles diferencias de origen entre audio y video. Examinar VFR y discontinuidades; no asumir que VFR por sí solo implica desincronía ni convertir indiscriminadamente.
- Detectar transitorios por envolvente/correlación local y proporcionar selección manual de marcas cuando la confianza sea insuficiente. La forma de onda de cámara y EMG puede diferir considerablemente.
- Si `a0,a1` son marcas en audio Ardour y `v0,v1` marcas en timeline del video, definir `Ta=a1-a0`, `Tv=v1-v0`, `drift=Tv-Ta`, `ppm=(Tv/Ta-1)*1e6`. Transformación video hacia timeline audio: `t_audio=a0+(t_video-v0)*Ta/Tv`. Factor de velocidad de reproducción del video = `Tv/Ta`. Desplazamiento inicial sin corrección de escala = `a0-v0`. Documentar signos y unidades. Rechazar intervalos inválidos.
- Informar offset, drift, ppm, muestras a 48 kHz y fotogramas a FPS real; indicar incertidumbre, confianza y si la desviación es irregular. Meta práctica: menos de un fotograma, no prometer cero absoluto. Validar alineación visual de púa.
- Preferir conservar intacta la mezcla musical y, si hace falta, corregir video antes de Edits mediante FFmpeg en un nuevo archivo. No modificar originales ni aplicar correcciones sin autorización. Si el desfase no es lineal, no forzar un único factor.

## 7. Arquitectura mínima propuesta
```text
BajoQuintoStudio/
  AGENTS.md
  README.md
  studio              # entrada CLI
  src/                # módulos Python o scripts pequeños
  config/             # configuración y detección local
  templates/          # plantillas compatibles verificadas
  presets/            # perfiles y presets
  projects/           # sesiones; excluir de git
  exports/            # WAV y reportes; excluir de git
  backups/            # copias locales; excluir de git
  tests/              # pruebas con fixtures sintéticos
```
Preferir Python estándar y subprocess con listas de argumentos; dependencias adicionales solo si justificadas. No desarrollar GUI en el MVP. Usar configuración local para rutas y hardware detectado. Mantener documentación de operación y reversión.

## 8. Contrato CLI propuesto
- `studio diagnose`: auditoría de solo lectura e informe.
- `studio setup --dry-run`: plan de cambios, sin aplicarlos. `studio setup`: cambios aprobados, backup y validación.
- `studio new URL_O_ARCHIVO --name NOMBRE`: crear exclusivamente una carpeta nueva `PWD/NOMBRE`, donde PWD es el directorio de invocación, aunque el ejecutable esté en otro repositorio. Nunca usar implícitamente la carpeta del script ni una sesión existente como destino. Descarga autorizada con cookies Firefox por defecto (opciones `--cookies-from-browser PERFIL` y `--no-cookies`), conservación de fuente y preparación WAV. Admitir audio local para material propio. Rechazar destinos existentes; conservar archivos parciales ante errores. Se crea una sesión básica en `session/` mediante `ardour9-new_session` y dos pistas mediante `ardour9-lua`; validar XML y presencia de pistas antes de anunciar éxito. La referencia se copia dentro de la sesión y se coloca a 5 s, con fader −6 dB y sin efectos. Para XML 7003 se usa un añadido mínimo de fuentes/región sobre la sesión recién generada, respaldada, y se carga y guarda con Lua oficial para verificar duración y posición; no editar sesiones existentes con este mecanismo. Plantilla con efectos y apertura automática siguen pendientes. `studio finish CARPETA` completa una carpeta preparada sin descargar, solo si no existe `session/`.
- `studio validate ARCHIVO.wav`: informe de formato, duración, sonoridad y picos.
- `studio sync VIDEO.mp4 AUDIO.wav`: diagnóstico de sincronía, sin editar originales; permitir marcas manuales y referencia seca opcional.
- `studio backup` / `studio restore`: listar y restaurar configuraciones respaldadas con selección explícita y confirmación antes de sobrescribir.
Los comandos son objetivos del proyecto, no herramientas ya existentes. Añadir `--help`, mensajes de error y códigos de salida coherentes.

## 9. Orden de implementación y criterios de aceptación
1. Auditoría, README y plan reversible. Ningún cambio de sistema sin aprobación.
2. CLI de descarga/conversión y validación WAV. Pruebas locales sintéticas sin Internet; comprobar estéreo y mono, 44.1 a 48 kHz, 48 kHz nativo, picos float y rutas Unicode.
3. Configuración y plantilla Ardour nueva e independiente. Comprobar que abre sin errores, contiene dos pistas y master, enrutamiento correcto, canción a 5 s, plugins identificados y grabación seca. Probar idempotencia y no sobrescritura. Para sesiones existentes, preservar pistas, medios, mezcla, posiciones y exportación.
4. Perfil de exportación y validación de WAV. Verificar rango, duración, conservación de marcas y reproducción. Registrar pasos manuales no automatizables.
5. Calibración asistida y prueba real de 10–15 min: cero XRUNs observados, sin clipping ni doble monitorización, alineación con acompañamiento. Requiere hardware y usuario.
6. Diagnóstico sync con fixtures de offset positivo/negativo, drift positivo/negativo, marcas ambiguas, FPS fraccional y timestamps; verificar resultados frente a valores conocidos. Después prueba real con teléfono y Edits.
7. Documentar limitaciones y flujo cotidiano. Solo considerar GUI cuando el CLI sea fiable.

## 10. Inicio de trabajo para Codex
Lee este archivo completo. Empieza exclusivamente por la fase de auditoría y por inspeccionar el directorio de trabajo. Si el hardware o software no está disponible, registra qué falta y prepara pruebas locales sin inventar resultados. Presenta hallazgos y plan de implementación por etapas; continúa con el MVP no destructivo cuando sea viable. No declares configurado, calibrado o sincronizado aquello que no hayas verificado. Mantén un registro breve de decisiones y pruebas en README o un archivo de estado del proyecto.


## Plantilla básica vigente de la CLI
Para sesiones nuevas, la petición actual del usuario prevalece sobre los objetivos iniciales: acompañamiento −12,10 dB, instrumento y Master a 0 dB, ACE EQ según README y monitorización de disco para escucha directa por hardware. Ambas pistas al Master; Master solo a L/R de `config/routing.json` privado. Conservar los cinco segundos iniciales de la CLI. No copiar tomas ni datos privados a una plantilla pública. La ganancia física y Direct Monitor no se automatizan. La calibración ALSA se realiza con el procedimiento integrado de audio de Ardour y cable de retorno conectado por el usuario. La CLI consulta sus ajustes persistidos, pero no mide ni certifica la latencia. `studio calibration --apply` en ALSA es solo lectura; `new` y `finish` requieren la misma interfaz de entrada/salida y 48 kHz guardados, conservando buffer, períodos y latencias de Ardour. Usar `backend: "ALSA"`, `device` exacto y puertos `system:capture_N`/`system:playback_N` verificados. El formato externo XML 7003 es `ALSA;;<device>`, comprobado en sesión guardada por Ardour 9. `STUDIO_ARDOUR_CONFIG` puede seleccionar el archivo de preferencias para lectura. No confundir la clave de conexiones con el backend `ALSA`.

La compatibilidad JACK/PipeWire permanece optativa con configuración separada: únicamente ese backend reaplica su perfil local validado y prepara ajustes temporales. Nunca trasladar `ProcessLatency` ni offsets a ALSA; rechazar perfiles mezclados. No instalar servicios ni imponer offsets universales. Mantener Direct Monitor físico y monitorización de disco, ambas pistas al Master y Master a la interfaz, preservando sesiones existentes. No reescribir evidencia histórica de PipeWire. Al cambiar una sesión existente, verificar en una copia que tomas, medios, mezcla, posiciones y exportación permanecen intactos.


## Criterio vigente tras la revisión de captura (7 de diciembre de 2026)

La última captura de prueba revisada presenta margen digital adecuado; conservar
la ganancia física, los niveles, EQ, monitorización y ruteo actuales. No aplicar
normalización, limitador, nuevos presets ni valores de plantilla sobre la sesión
existente sin evidencia de un problema. Esta decisión no cambia los valores de
las plantillas para proyectos nuevos.

Antes de evaluar otra toma, localizar la sesión reciente real y comprobar qué fuente
usa la playlist activa; no asumir que sigue siendo la sesión anterior. Medir el WAV
original con herramientas compatibles con float (pico, RMS y true peak), separando
captura seca de fader y mezcla. No perseguir LUFS de máster en una pista de instrumento.
Un pico inferior a 0 dBFS descarta alcanzar el techo digital en el archivo, pero no
prueba ausencia de distorsión analógica, problemas audibles o errores de sincronía.
Guardar cifras, nombres, rutas y evidencia en `private/capture-review-*/`, fuera de
Git; documentar públicamente la decisión y los límites. La revisión actual valida
niveles de captura, no una masterización, medición de latencia ni prueba de XRUNs.
