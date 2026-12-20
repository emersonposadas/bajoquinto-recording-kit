# BajoQuintoStudio

CLI local para grabar bajo quinto norteño en Ardour, preparar una mezcla WAV y sincronizarla manualmente con video en Instagram Edits. Prioriza fidelidad, estabilidad y conservación de originales; no publica en Instagram.

## Uso y requisitos

Con `studio` en PATH, desde el directorio donde quieras crear el proyecto:

```bash
studio new 'URL_AUTORIZADA' --name 'Mi canción'
studio new '/ruta/audio propio.wav' --name 'Toma nueva'
studio finish '/ruta/proyecto preparado'
studio new '/ruta/audio.wav' --name 'Variante' --profile professional
studio diagnose --output private/auditoria-nueva.json
studio calibration
studio validate '/ruta/mix_sync.wav' --music 5 185 --json
```

- `new` crea exclusivamente `PWD/NOMBRE`, aunque el ejecutable esté en otro directorio; rechaza destinos existentes. `finish` requiere `backing.wav` y ausencia de `session/`, sin volver a descargar. Ambos conservan archivos parciales ante errores.
- Requiere Python 3, FFmpeg/ffprobe, Ardour 9 (`ardour9-new_session`, `ardour9-lua`) y ACE EQ; yt-dlp para URLs. Los perfiles avanzados necesitan los plugins indicados abajo. No se instalan dependencias ni se sustituyen plugins ausentes silenciosamente.
- Descargas autorizadas: `bestaudio`, sin playlists, cookies Firefox por defecto; opciones `--cookies-from-browser PERFIL` o `--no-cookies`. Se conserva `--remote-components ejs:npm`; no se exportan cookies ni se registra la salida de yt-dlp.
- Conserva fuente y decodifica una vez a WAV PCM float32/48 kHz, mono o estéreo, sin normalización, EQ, compresión ni cambio deliberado de velocidad/duración. FFmpeg usa `aresample=48000:filter_size=64`; WAV no recupera calidad perdida en la fuente. `format.json` verifica formato, no sustituye `validate`.
- La sesión se genera con utilidades oficiales; la importación XML 7003 se limita a la sesión nueva, con respaldo y carga/guardado Lua para validar posición y duración. No ejecutar los Lua directamente sobre sesiones personales.

```text
Mi canción/
  source.* o source/       # fuente conservada
  backing.wav              # WAV preparado
  format.json, preparation.log, LEEME.txt
  session/
    Mi canción.ardour
    export/                # carpeta normal predeterminada de Ardour
    interchange/           # medios copiados y tomas
    peaks/, analysis/, plugins/, ...
```

Mover y respaldar la carpeta completa. La CLI no centraliza medios ni exportaciones en su repositorio. Ayuda: `studio --help` y `studio COMANDO --help`.

## Configuración y calibración

Copiar `config/routing.example.json` a `config/routing.json`, con backend y puertos reales de instrumento y Master L/R; también se admite `STUDIO_ROUTING_CONFIG`. La configuración, sesiones, informes, logs y respaldos personales permanecen fuera de Git (`private/` para contexto local). No publicar inventarios, rutas personales ni credenciales.

**Flujo vigente: ALSA directo y calibración nativa de Ardour.** `calibration` solo lee ajustes guardados; `--apply` falla sin escribir. `new`/`finish` no ejecutan PipeWire, no exigen perfil PipeWire ni duplican offsets. Requieren entrada/salida de la interfaz configurada y ajustes ALSA guardados a 48 kHz; esto no certifica el motor activo. Backend desconocido se rechaza sin cambios. JACK/PipeWire es una alternativa explícita: [calibración legacy](CALIBRACION_PIPEWIRE_LEGACY.md).

Objetivos iniciales, no valores efectivos comprobados: misma Scarlett de entrada/salida, 48 kHz, buffer 256 (512 si hay XRUNs), tres períodos solo si son compatibles y estables, captura float32 o PCM24, Direct Monitor sin duplicación, Audio Time y sin sincronía externa/pull-up/down cuando estén disponibles. Conservar DSP/disco predeterminados y desactivar MIDI solo si no se necesita. No limitar canales físicos del controlador. Float no mejora el ADC ni evita clipping analógico; el buffer no cambia la calidad de una captura sin errores.

Para calibrar: sesión independiente sin plugins, cable **LINE → LINE**, phantom y Direct Monitor apagados, niveles bajos y retorno sin salida que provoque realimentación. El usuario realiza conexiones y usa la calibración de Ardour; verificar después con una grabación. No inventar offsets ni aplicarlos dos veces. Repetir cuando cambie la ruta/dispositivo/frecuencia/buffer y corresponda. Ajustes guardados no equivalen a calibración física.

## Sesión nueva: cinco pistas y Master

Todos los perfiles crean `Cancion_Original`, `Bajo_Quinto`, `Microfono`, `Voz` y `Voz_Segunda`. Acompañamiento copiado a **5 s**, sin ajustar al tempo; las otras playlists empiezan vacías e independientes. Captura mono centrada y seca, MonitorDisk, micrófono/voces desarmados. Todas las pistas van al Master estéreo y este solo a L/R de la configuración privada.

Entrada compartida de micro y voces: `--mic-input PUERTO` → `microphone_input` privado → `system:capture_2` en ALSA por petición del usuario. Debe ser distinta de la entrada del instrumento; comprobar correspondencia física. JACK sin entrada explícita deja micro/voces desconectados con aviso; nunca trasladar nombres ALSA a JACK.

### Perfiles de mezcla

`integrated` es el predeterminado. `--profile basic|professional|featured|integrated` se admite en `new` y `finish`; solo afecta a sesiones nuevas.

| Control | integrated | basic | professional | featured |
|---|---|---|---|---|
| Canción | −32,36565247 dB | −12,10 dB | −12,10 dB | −21,32 dB |
| Bajo quinto | 0 dB, EQ A activa | Igual | EQ A activa; extras bypass | EQ B y compresor activos |
| Micrófono | −3 dB, sin plugins | −∞, sin plugins | Igual a basic | Igual a basic |
| Ambas voces | −12 dB provisional, EQ vocal activa | Igual | Igual | Igual |
| Master | Fader 0 dB, Trim +11 dB; sin limitador | Fader 0 dB | Fader 0 dB; LSP bypass | Fader 0 dB; LSP activo, entrada ≈+10 dB |

**No sumar otra vez +11 dB al exportar integrated.** Tampoco añadirle el −0,3 dB histórico de featured. Los niveles aprobados son puntos de partida: no garantizan balance, sonoridad ni techo para otra toma. Las ganancias de reproducción no atenúan la captura ni Direct Monitor.

**EQ A del instrumento:** ACE antes del fader: 70 Hz/−2 dB; 300/−1,5, ancho 1,2; 1000/0, ancho 1; 1800/+1,5, ancho 1,2; 6000/0, ancho 1; 7500/−1; ganancia interna −1 dB. No trasladarla a voces.

**EQ vocal:** ACE activa antes del fader, Enable interno activo, automatización Off, ganancia interna 0 dB; bandas restantes y shelves planos. «Ancho» es Bandwidth ACE, no Q.

| Banda | Voz principal | Voz_Segunda |
|---|---|---|
| 1 | 500 Hz / −1,5 dB / ancho 1,2 | 350 Hz / −1,5 dB / ancho 1,2 |
| 2 | 1000 Hz / 0 dB / ancho 1 | 600 Hz / −1 dB / ancho 1 |
| 3 | 2500 Hz / +1 dB / ancho 1 | 2500 Hz / +0,5 dB / ancho 1 |

Propuesta conservadora basada en análisis autorizado, pendiente de aprobación por escucha A/B a igual volumen. No añade HPF, compresión, reverb ni de-esser vocal por defecto. Recuperación: bypass de ACE en las voces, sin mover tomas ni alterar faders.

### Variante professional y balance featured

Plugins y controles contrastados con TTL locales y sesiones guardadas; no inventar IDs ni sustituir faltantes. En `professional` solo EQ A está activa; los extras permanecen en bypass:

| Extra | Ajuste y límites |
|---|---|
| HPF x42 mono | 35 Hz, resonancia 0,7; pendiente de 12 dB/oct propuesta, no certificada por medición |
| EQ B ACE | Shelves 70/−1 y 7500/−1 dB; bandas 300/−1,5, 1800/+1,5, 3500/+1, 6000/+0,5; ancho 1,2 en 300/1800, resto predeterminado |
| Compresor ACE | 2:1, ataque 25 ms, release 100 ms, knee 4 dB, makeup 0; threshold inicial predeterminado, ajustar por toma para 2–3 dB en golpes fuertes |
| EQ complementaria en canción | 1800/−1,5 y 3500/−1 dB; sin compresor adicional |
| Dragonfly Room estéreo | Decay 0,7 s, predelay 15 ms, tamaño 8 m; dry 100 %, early 3 %, late 4 %: no equivalen a wet total calibrado del 7 %; sin bus adicional |
| LSP Limiter Stereo | Modo declarado True Peak/24 bit, threshold equivalente a −1 dB; entrada/salida unidad, boost/ALR/dither apagados; antes del fader Master |

Comparar A/B desactivando A al activar B. No activar extras sin escucha y comprobación de transitorios/PDC. Preservar el grave del instrumento (La1 = 55 Hz si esa es su afinación); EQ/HPF solo si aportan mejora. Ganancia previa al limitador, fader posterior 0 dB; buscar reducción ocasional de 0–2 dB, no limitación permanente. Un limitador de muestras no debe etiquetarse como true peak. El render sintético LSP midió entre −2 y −0,9 dBTP; no garantiza techo universal.

`featured` activa EQ B y compresor (threshold 0, makeup 0, automatización Off); EQ A y HPF tienen **Enable interno 0**, aunque el inserto parezca activo. Reverb y EQ complementaria siguen bypass. Master LSP activo, entrada ≈+10 dB y salida unidad. La comparación aprobada incluía **−0,3 dB externos al exportar**, no incorporados al Master: para reproducir ese margen usar float y `export-wav --gain-db -0.3` una sola vez. No transferirlo a otros perfiles.

### Apariencia

Alturas: cinco pistas **116 px**, Master **66 px**. Colores fijos por función:

| Canción | Bajo quinto | Micrófono | Voz | Segunda voz | Master |
|---|---|---|---|---|---|
| Azul `#6299CF` | Ámbar `#E3AD62` | Verde agua `#65B8A6` | Violeta `#A58BD4` | Malva `#C49ACA` | Gris azulado `#899AAE` |

Color por PresentationInfo Lua; altura por `Extra/UI/GUIObjectState` XML 7003 en sesión nueva, con respaldo/escritura atómica. El [intérprete headless](https://manual.ardour.org/lua-scripting/) no incluye el Editor. No copia ventanas/IDs personales ni cambia audio; personalizar o revertir altura/color en Ardour y guardar.

## Grabación y escucha

1. Afinar, revisar batería EMG, conectar instrumento (INST inicialmente; probar LINE si satura), AIR apagado inicialmente. Ajustar físicamente con rasgueos fuertes: picos orientativos −12 a −6 dBFS, sin clipping. Phantom apagado para EMG; para micrófono depende del modelo/interfaz, no aplicar la regla de EMG ciegamente.
2. Auriculares y Direct Monitor físico; mantener MonitorDisk para evitar doble escucha. Para quinto con micro armar ambas pistas; para cada voz armar solo `Voz` o `Voz_Segunda` y grabar por turnos. Las tres pistas de micro comparten entrada: armarlas juntas duplica señal, no separa fuentes.
3. Iniciar cámara y Ardour antes de la canción. Hacer tres golpes de púa con cuerdas apagadas visibles y audibles tanto en EMG como en teléfono; repetir al final con margen. Comprobarlo en una prueba corta. Conservar originales, marcas y posiciones.
4. Video vertical 9:16, 1080×1920, 30/60 FPS según luz/equipo, preferentemente CFR, velocidad 1× y audio de cámara activo. Conservar FPS reales, incluidos 29,97/59,94; no convertir VFR indiscriminadamente.
5. Desarmar al terminar; **desarmar no silencia tomas previas**. Comprobar playlists emparejadas de pastilla/micro. Escuchar suma en mono: si pierde cuerpo, comparar colocación y polaridad; invertir polaridad no corrige cualquier retardo. No desplazar tomas ni reutilizar calibración para distancia acústica.
6. Ajustar por canción, comparar referencias autorizadas a igual volumen y escuchar rasgueo, bordones, aspereza y dinámica en auriculares/mono/teléfono. Verificar XRUNs, clipping y alineación con acompañamiento. Las métricas no certifican calidad profesional.

## Escenas y combinaciones

| Escena nativa | Estado recuperado |
|---|---|
| 1 — GRABAR | Estado inicial del perfil, faders y Trim; no arma automáticamente |
| 2 — EXPORTAR REEL | Balance del perfil con canción/quinto/micro, voces silenciadas, sin solos, desarmado y MonitorDisk |

Con transporte detenido, pulsar el **número**. Para personalizar: recuperar, ajustar, clic derecho → Store/Guardar y guardar sesión. Micro a −∞ en basic/professional/featured permanece así hasta ajustarlo. Los niveles se sustituyen, no se suman.

Las [escenas](https://manual.ardour.org/mixing/mixer-scenes/) guardan controles de plugins, panorama, mute/solo, armado y monitorización; **no** cadena/bypass, playlists, rango ni formato. Una escena personalizada puede rearmar; revisar automatización. La creación usa Lua oficial, conserva estado inicial y rechaza escenas 1/2 ocupadas o automatización activa incompatible. No exporta archivos automáticamente.

Para mezclar manualmente, quitar solos, silenciar pistas excluidas y seleccionar Master L/R:

| Resultado | Pistas audibles |
|---|---|
| Quinto y canción | Bajo_Quinto + Microfono* + Cancion_Original |
| Quinto y primera voz | Bajo_Quinto + Microfono* + Voz |
| Quinto y dos voces | Bajo_Quinto + Microfono* + Voz + Voz_Segunda |
| Quinto, canción y dos voces | Las cinco* |

*Microfono solo si contiene la toma acústica deseada. Mantener rango/marcas comunes para versiones alineadas; sumar voces puede elevar el pico. Recuperación: GRABAR; Clear/Limpiar elimina escenas, pero no restaura controles. Dejar voces desarmadas y silenciar sus tomas para prescindir de ellas.

## Exportación y validación

`presets/BajoQuinto_Reels_Professional.format`: **WAV PCM24/48 kHz/estéreo, TPDF, sin normalización, limitador de exportación ni recorte de silencios**. Instalado localmente el 12-12-2026 con Ardour cerrado, respaldo y XML/bytes verificados. `_PCM16.format` permanece en el repositorio; la CLI no instala formatos. Selección GUI y compatibilidad Edits pendientes.

1. Exportar → **Formato**, selector inferior (no «Preajuste» superior): elegir BajoQuinto_Reels_Professional. En **Canales**, Master L/R; en **Intervalos**, rango explícito con prerrollo, marcas finales y cola. El `.format` no guarda canales, rango, playlists ni balance.
2. Exportar `mix_sync.wav` a un nombre nuevo. No sumar ganancias históricas, repetir dither ni alterar tempo/velocidad. `reference_sync.wav` seco requiere render separado con idéntico origen/rango. `mix_master.wav` limpio es opcional: documentar su offset respecto al archivo con marcas.
3. Medir archivo final: true peak objetivo ≤−1 dBTP; referencia −13 LUFS-I (−14 a −12), no requisito de Instagram ni motivo para destruir dinámica. Medir música separada de marcas; ajustar conservadoramente y conservar transitorios. No hay techo automático en integrated/basic.
4. Comprobar reproducción en teléfono. Usar PCM16 alternativo si PCM24 no es admitido, tras prueba real. Para instalar formatos en otra máquina: localizar carpeta, cerrar Ardour, respaldar y no sobrescribir; revertir retirando solo el añadido.

La cuantización CLI parte exclusivamente de Master **float estéreo/48 kHz sin dither**, no de PCM ya cuantizado:

```bash
studio export-wav '/ruta/mix_float.wav' '/ruta/mix_sync.wav' --start 0 --end 190 --json
studio export-wav '/ruta/mix_float.wav' '/ruta/mix_sync_16.wav' --start 0 --end 190 --bits 16
studio validate '/ruta/mix_sync.wav' --music 5 185 --json
```

`export-wav` aplica TPDF una vez, rango alineado a muestras e informa offset; rechaza destino existente y ganancia positiva. `--gain-db -0.5` atenúa explícitamente, sin normalizar/comprimir/limitar. No renderiza sesiones ni referencias secas automáticamente.

`validate` es de solo lectura: ffprobe para formato/duración, `astats` para pico de muestra/RMS aptos para float y `ebur128=peak=true` para LUFS-I/true peak sobremuestreado. No usar volumedetect para picos float sobre 0 dBFS. `--music INICIO FIN` separa sonoridad musical; picos se comprueban en todo el archivo. Silencio, señal bajo puerta EBU, duración insuficiente o métricas ausentes se indican. Pico a escala es indicio, no prueba de clipping, y no descarta saturación analógica previa.

Códigos de análisis/exportación: **0** sin advertencias; **1** fallo técnico/dependencia/entrada; **2** advertencias o métricas no disponibles (también sintaxis argparse). `export-wav` puede crear correctamente un WAV y devolver 2: revisar informe antes de repetir. `--json` va a stdout y fallos técnicos a stderr; guardar informes sin sobrescribir.

## Sincronización con video

```bash
studio sync '/ruta/video.mp4' '/ruta/mix_sync.wav' \
  --audio-marks 2 182 --video-marks 3 183.018 --uncertainty 0.01 --json
```

Diagnóstico sin editar originales: marcar el mismo golpe inicial/final en segundos de cada timeline, no PTS absolutos. Para marcas audio `a0,a1` y video `v0,v1`: `Ta=a1−a0`, `Tv=v1−v0`, offset `a0−v0`, deriva `Tv−Ta`, `ppm=(Tv/Ta−1)×10⁶`; transformación `t_audio=a0+(t_video−v0)×Ta/Tv`, velocidad de reproducción del video `Tv/Ta`. Offset positivo desplaza video más tarde; deriva positiva indica intervalo de video más largo. Rechaza intervalos inválidos y marcas fuera de duración; informa muestras a 48 kHz y fotogramas al FPS medio racional real.

`--uncertainty` es aportada por quien marca, no confianza automática. Se muestran start_time sin sumar offsets implícitos. Dos marcas no certifican CFR ni sincronía: verificar inicio/medio/final y púa visible. 48 kHz nominal no sincroniza relojes; offset constante se corrige desplazando, no cambiando velocidad. Meta práctica menor que un fotograma, sin prometer cero absoluto.

Pendientes: detección/correlación automática y selección asistida, referencia seca opcional, extracción de audio de cámara respetando PTS/orígenes, análisis completo VFR/discontinuidades y deriva no lineal. Si se autoriza corrección futura, conservar mezcla y corregir video en archivo nuevo; no forzar un único factor para deriva irregular.

En **Edits**, transferir WAV/video originales, importar, alinear marcas iniciales con audio de cámara o transitorios, comprobar finales, silenciar cámara y recortar ambos coordinadamente. Revisar inicio/medio/final antes de publicar manualmente. Verificar capacidades de la versión instalada; no asumir API móvil ni compatibilidad sin prueba.

## Conservación, pruebas y pendientes

Antes de intervenir en una sesión personal, leer `private/CONTEXTO_ACTUAL.md` y sus informes. No imponer valores de plantilla: conservar medios, playlists activas/inactivas emparejadas, regiones, posiciones, rango, tempo, conexiones y plugins. Comparar estado guardado actual; no promover `.pending` automáticamente. Validar en copia independiente, aplicar solo con Ardour cerrado, respaldo fechado, hashes y reemplazo atómico. No escribir preferencias activas ni sobrescribir originales/exportaciones.

Ante creación fallida, conservar parciales/logs/backups; `finish` rechaza `session/` existente. Usar otro destino o mover manualmente la carpeta parcial a un respaldo tras cerrar Ardour, sin borrar tomas. Recuperar una sesión solo desde el respaldo identificado y conservando primero su estado más reciente. No existen comandos `setup`, `backup` ni `restore`.

Suite: `python3 -m unittest discover -s tests -v`. Usar `XDG_CONFIG_HOME` temporal comprobado y verificar hashes personales, incluidos recientes; no dejar ensayos en proyectos recientes. Si el aislamiento no es viable, registrar entradas añadidas y limpiar solo esas con Ardour cerrado, respaldo y escritura atómica; nunca vaciar/restaurar indiscriminadamente la lista.

**Última regresión de código (20-12-2026): 24 pruebas pasadas**, compilación Python y `git diff --check` correctos. Cobertura: cuatro perfiles, cinco pistas, EQ y escenas/recuperación, ALSA sin comandos PipeWire incluso en errores, backend desconocido, legacy idempotente, Unicode/no sobrescritura, mono/estéreo 44,1/48 kHz PCM16/24/float, silencio/sobreescala, dependencias inválidas, TPDF, exportaciones reales Ardour, limitador sintético, offset/deriva de ambos signos y FPS fraccional. Alturas/colores comprobados también tras reapertura/guardado. Los primeros intentos bloqueados por el sandbox y repeticiones correctas constan en logs privados; preferencias, recientes y referencia personal quedaron intactos. Exportar con ardour9-export no certifica que aplique el `.format` ni TPDF; TPDF se ejercita con export-wav.

**Pendientes físicos:** GUI (apariencia, escenas, formato), señal/puertos y calibración efectiva, escucha A/B vocal/instrumental, fase/PDC/transitorios, Direct Monitor, prueba real 10–15 min con XRUNs observados y teléfono/Edits. No declarar configurado, calibrado, sincronizado o profesional aquello no verificado. La compactación documental del 20-12-2026 no cambia código ni constituye una nueva prueba física.
