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
| Backend | ALSA directo (actual, informado por el usuario); PipeWire/JACK solo como alternativa explícita |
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

- Pista estéreo `Cancion_Original`, sin efectos, fader inicial -12,10 dB, importación copiada al proyecto.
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
- Compresor: ratio 2:1, attack 25 ms, release 100 ms, knee suave si disponible; ajustar threshold para 2–3 dB de reducción en golpes fuertes, no compresión permanente.
- Reverb sala pequeña: decay ~0.7 s, pre-delay ~15 ms, wet ~7% en inserto; ajustar según canción.
- Panorama centro por defecto; balance por escucha. Acompañamiento -12,10 dB como inicio, no objetivo obligatorio.
- Evitar procesamiento agresivo del master y cambios de velocidad/tempo/posición. Verificar compensación de plugins. Preservar marcas de sincronización audibles en la exportación destinada a Edits; automatizar bypass en las marcas o exportar referencia seca adicional si necesario.
- Objetivo de true peak <= -1 dBTP; LUFS orientativos -14 a -12, no requisito de Instagram. Ajustar niveles sin destruir dinámica; no forzar sonoridad con limitación agresiva.

### F. Exportar
Validar formato, dither y rango de exportación en el teléfono de destino antes de cambiar un flujo existente.

Perfil `BajoQuinto_Reels_Professional` (propuesto; conservar perfiles previos): WAV PCM 24-bit, 48000 Hz, estéreo desde Master L/R. Dither triangular al reducir a entero, si disponible; sin normalización, trim de silencios ni cambios de velocidad. Definir rango explícito desde inicio hasta después de marcas finales y cola necesaria. Exportar `mix_sync.wav` con marcas, y opcionalmente `reference_sync.wav` seco con idéntico origen y rango. Perfil alternativo PCM 16-bit/48 kHz estéreo si el teléfono/Edits no admite el de 24 bits. Validar con ffprobe y medición de true peak/LUFS, duración y clipping. No confundir el archivo con marcas con un máster musical limpio: opcionalmente exportar `mix_master.wav` con rango musical y documentar su offset respecto a `mix_sync.wav`.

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
- `studio new URL_O_ARCHIVO --name NOMBRE`: crear exclusivamente una carpeta nueva `PWD/NOMBRE`, donde PWD es el directorio de invocación, aunque el ejecutable esté en otro repositorio. Nunca usar implícitamente la carpeta del script ni una sesión existente como destino. Descarga autorizada con cookies Firefox por defecto (opciones `--cookies-from-browser PERFIL` y `--no-cookies`), conservación de fuente y preparación WAV. Admitir audio local para material propio. Rechazar destinos existentes; conservar archivos parciales ante errores. Se crea una sesión básica en `session/` mediante `ardour9-new_session` y dos pistas mediante `ardour9-lua`; validar XML y presencia de pistas antes de anunciar éxito. La referencia se copia dentro de la sesión y se coloca a 5 s, con fader −12,10 dB y sin efectos. Para XML 7003 se usa un añadido mínimo de fuentes/región sobre la sesión recién generada, respaldada, y se carga y guarda con Lua oficial para verificar duración y posición; no editar sesiones existentes con este mecanismo. ACE EQ básico ya documentado como implementado; comprobar código real. Perfil de mezcla avanzado y apertura automática pendientes. `studio finish CARPETA` completa una carpeta preparada sin descargar, solo si no existe `session/`.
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
Para sesiones nuevas, la petición actual del usuario prevalece sobre los objetivos iniciales: acompañamiento −12,10 dB, instrumento y Master a 0 dB, ACE EQ según README y monitorización de disco para escucha directa por hardware. Ambas pistas al Master; Master solo a L/R de `config/routing.json` privado. Conservar los cinco segundos iniciales de la CLI. No copiar tomas ni datos privados a una plantilla pública. La ganancia física y Direct Monitor no se automatizan. El usuario confirma que actualmente usa ALSA directo y calibración automática de Ardour. Esta información sustituye las instrucciones anteriores de reaplicación PipeWire para el flujo actual. La CLI debe adaptarse tras inspección; no aplicar offsets dobles, no llamar a `pw-cli`/`pw-metadata` en ALSA, no cambiar de backend automáticamente y no sobrescribir la calibración existente. Los valores efectivos deben verificarse localmente.

## 11. Encargo prioritario para la próxima ejecución

La prioridad es calidad profesional de reels donde el bajo quinto es protagonista, sin comprar hardware. Leer README y estas instrucciones completas; ejecutar auditoría de solo lectura y después implementar cambios reversibles en el repositorio, no limitarse a redactar un plan. Respetar autorizaciones de la sección 3. No modificar grabaciones, sesiones existentes ni preferencias activas. No asumir que la implementación histórica coincide con el estado actual.

1. **ALSA:** detectar backend, puertos, dispositivo, frecuencia, períodos y buffer efectivos. Revisar `studio calibration`, `new`, `finish`, configuración privada, tests y scripts. Separar ALSA de PipeWire, preservar calibración nativa de Ardour. En ALSA, diagnóstico de solo lectura; `--apply` no debe simular que puede aplicar la calibración ni modificar PipeWire. Si no existe API soportada, documentar paso manual. Conservar configuración legacy sin migración destructiva. Probar que en ALSA no se invoca ningún comando PipeWire, incluidos caminos de error; ante backend desconocido no cambiar nada. Verificar puertos de ALSA reales, no reutilizar nombres JACK/PipeWire. No bloquear la creación ALSA por ausencia de un perfil PipeWire.
2. **Plantilla:** conservar la básica vigente y preparar variante opt-in profesional independiente con los parámetros de la tabla del README. Instrumento mono centrado y captura seca; EQ actual como referencia A, variante B con filtros disponibles realmente comprobados; compresor 2:1/25 ms/100 ms y 2–3 dB en golpes fuertes, reverb opcional estéreo, EQ complementaria opcional en acompañamiento. No inventar threshold fijo ni IDs LV2. No activar procesamiento experimental por defecto hasta comparación a igual volumen en grabación real. Mantener acompañamiento −12,10 dB inicial a 5 s, instrumento y Master a 0 dB de partida; ajuste de mezcla por canción. No comprimir de nuevo el acompañamiento por defecto. Validar PDC, ausencia de monitorización duplicada, conexiones y preservación de transitorios.
3. **Master y exportación:** implementar perfil `BajoQuinto_Reels_Professional` según README usando mecanismos soportados por Ardour. Ganancia previa al limitador, techo true peak −1 dBTP si disponible y reducción ocasional 0–2 dB; si falta limitador true peak, no etiquetar un limitador de picos de muestra como tal. Medir archivo final y ajustar conservadoramente. Referencia −13 LUFS-I (−14 a −12), sin forzarla. WAV PCM24/48 kHz/estéreo, TPDF si disponible al cuantizar, sin normalización ni trim automático, con PCM16 alternativo comprobado. No aplicar dither dos veces. Rango explícito, marcas y cola; `mix_sync.wav`, referencia seca opcional y máster limpio opcional con offset. Medir sonoridad musical separadamente de marcas. Nunca sobrescribir exportaciones sin autorización. No prometer compatibilidad Edits sin prueba real.
4. **Validación:** implementar `studio validate` no destructivo con ffprobe y FFmpeg, salida legible y JSON opcional, códigos de salida documentados. Verificar formato, duración, LUFS-I, true peak, pico de muestra y posibles indicios de clipping; diferenciar fallo técnico, advertencia de sonoridad y métrica no disponible. No declarar ausencia de clipping analógico previo. Probar fixtures mono/estéreo, 44,1/48 kHz, PCM16/24 y float, silencio, señales con picos superiores a escala en float, rutas Unicode, entradas inválidas y errores de dependencias. No modificar archivos analizados. Añadir prueba de exportación real mediante Ardour si disponible; no simular éxito.
5. **Sincronía y escucha:** conservar marcas iniciales/finales, no mover tomas existentes ni modificar tempo. Implementar diagnóstico `studio sync` según sección 6 cuando sea viable, sin editar originales. Verificación manual en Edits, teléfono, auriculares y mono; comparar con referencias autorizadas a igual volumen. Revisar protagonismo, rasgueo, bordones, ausencia de aspereza y dinámica. Realizar prueba física de 10–15 min con usuario cuando sea posible; registrar XRUNs y alineación. No declarar resultado profesional sin escucha ni medición real.
6. **Entrega:** ejecutar suite de regresión, documentar cambios, comandos reales, pruebas pasadas/fallidas, pasos manuales y reversión. Actualizar README y AGENTS para distinguir implementado, propuesto y verificado. Mantener datos privados fuera de Git y no instalar paquetes ni tocar servicios sin autorización. Si una parte no es viable, dejarla explícitamente pendiente y completar las demás sin bloquear el trabajo.


## 12. Estado posterior al encargo prioritario (2026-12-08)

- Se leyó la documentación completa y se auditó el entorno sin abrir dispositivos. Informes y logs en `private/`; no publicar inventarios ni valores personales. Preferencias de Ardour comparadas con la lectura inicial, sin cambios. No había PCM efectivos legibles: ajustes guardados no certifican estado activo.
- ALSA: `calibration` solo lee; `--apply` falla explícitamente sin escribir. `new`/`finish` no usan PipeWire ni exigen su perfil en ALSA. Backend ausente/desconocido se rechaza. Legacy JACK conservado con selección explícita; creación sin reaplicación automática.
- `new`/`finish --profile professional`: variante nueva mediante Lua oficial; básica predeterminada intacta. EQ A activa; HPF x42, EQ B ACE, compresor ACE, EQ complementaria, Dragonfly Room estéreo y LSP Limiter Stereo en bypass. Parámetros e IDs verificados con TTL y sesión guardada. No sustituir plugins ausentes silenciosamente. Ver README para valores, comparación A/B y límites de reverb/HPF.
- Master: modo LSP declarado True Peak/24 bit, threshold equivalente a −1 dB, boost/ALR/dither apagados; ganancia previa dentro del plugin. Fader posterior a 0 dB. Render sintético activado y medido; no garantía universal de techo ni de PDC físico.
- Perfiles `.format` PCM24/16 en `presets/`, basados en formatos locales; no instalados globalmente ni verificados en GUI. Elegir Master L/R y rango aparte. `export-wav` cuantiza float estéreo/48 kHz con TPDF, rango explícito, atenuación opcional y no sobrescritura. No procesa sesiones existentes ni exporta referencia seca automáticamente.
- `diagnose --output ARCHIVO_NUEVO`, `validate` con JSON opcional y rango musical, y `sync` con marcas manuales implementados. Códigos y ejemplos en README. La sincronía automática, análisis completo de PTS/VFR y corrección de medios siguen pendientes; no afirmar sincronización verificada por dos marcas.
- Pruebas con fixtures y sesiones temporales: análisis de formatos, silencio y float sobre escala; aislamiento ALSA, Unicode/no sobrescritura; exportación real Ardour PCM16/24; limitador medido y variante guardada. El aislamiento del ejecutor impedía crear sesiones; pruebas Ardour repetidas fuera del aislamiento con éxito. Logs privados. No se usaron tomas personales.
- Pendientes físicos: escucha A/B, PDC/transitorios, calibración efectiva, puertos/señal, Direct Monitor, XRUNs 10–15 min y teléfono/Edits. No certificar calidad profesional sin escucha real. `setup`, `backup`, `restore` siguen sin implementar.
- Recuperación: básica para nuevas sesiones, extras de variante en bypass; conservar carpetas parciales, fuentes, logs y backups fechados. No invocar scripts Lua directamente en sesiones existentes. No revertir los cambios previos del usuario en README/AGENTS ni eliminar documentación legacy. Consultar procedimiento detallado en README.

Resultado final de esta ejecución: 17 pruebas pasadas en la suite completa, `git diff --check` y compilación Python correctos. Las verificaciones físicas indicadas siguen pendientes.


## 13. Perfil de creación `featured` (2026-12-09)

Petición posterior del usuario: incluir el balance B aprobado en la creación de proyectos. Implementado como perfil explícito `new`/`finish --profile featured`; conservar `basic` predeterminado y `professional` sin alterar. Acompañamiento −21,32 dB a 5 s; instrumento y Master 0 dB. EQ A y HPF con Enable interno apagado, EQ B activa, compresor 2:1/25/100/knee4/threshold0/makeup0 activo con automatización Off; reverb y EQ complementaria en bypass. LSP Master activo con entrada aproximadamente +10 dB, salida unidad, modo True Peak/24 bit y threshold −1 dB. No tratar estos niveles como universales: validar cada toma/canción.

La comparación B tenía una atenuación externa adicional de −0,3 dB al exportar; está documentada en README y LEEME del proyecto, no incorporada al Master. Evitar doble aplicación. La plantilla contiene solo ajustes, sin medios personales ni automatización heredada. Distinguir estado del inserto y control interno Enable: los indicadores externos solos no bastan para afirmar procesamiento activo. No escribir sesiones abiertas; comparar su estado guardado después de que el usuario guarde en Ardour. Informes específicos de la sesión abierta permanecen en `private/`.

Regresión posterior a `featured`: 18 pruebas pasadas, incluidas creación real del perfil y exportaciones Ardour de regresión; compilación Python y `git diff --check` correctos. La validación de la sesión activa fue solo lectura del estado que el usuario guardó; las métricas de una toma anterior no se trasladan a la nueva.

## 14. Micrófono opcional (2026-12-11)

`new`/`finish --mic-input PUERTO` añade `Microfono` mono a una sesión nueva, compatible con los tres perfiles. Puerto explícito del backend y distinto del instrumento; no asumir que existe ni que corresponde físicamente a Input 2. Sin plugins, MonitorDisk, fader −∞ inicial y salida al Master; captura seca independiente. Omitir la opción conserva el flujo previo. No modificar sesiones existentes ni configuración privada. El fader no atenúa captura ni Direct Monitor. Para mezcla EMG/micro comprobar fase en mono y headroom; no aplicar offsets ni procesamiento automático. Phantom depende del micrófono y de la interfaz, no aplicar ciegamente la regla de EMG. Flujo manual y recuperación en README. Prueba física y escucha pendientes.

Regresión final de micrófono: 21 pruebas pasadas fuera del aislamiento, con sesiones temporales y audio sintético; compilación Python y `git diff --check` correctos. Los intentos fallidos y su corrección constan en logs privados. No se verificó hardware ni escucha.

## 15. Micrófono siempre creado, armado opcional (2026-12-11)

Esta petición sustituye el carácter opt-in de la sección 14: `new` y `finish` siempre crean tres pistas y Master, para todos los perfiles. `Microfono` empieza desarmado, mono, centrado, seco, MonitorDisk y fader −∞. El usuario activa o no su armado de grabación en Ardour; desarmar no silencia tomas previas. Entrada: override `--mic-input`, luego `microphone_input` privado, luego `system:capture_2` en ALSA por petición del usuario. La señal y correspondencia físicas siguen pendientes de comprobar. JACK sin puerto explícito crea el micro desconectado con aviso; nunca trasladar nombres ALSA. No modificar sesiones existentes ni preferencias. Mantener el resto del perfil elegido.

Regresión del flujo predeterminado: 22 pruebas pasadas con sesiones temporales fuera del aislamiento; compilación Python y `git diff --check` correctos. Documentación y ejemplo de configuración actualizados.

## 16. Balance `integrated` predeterminado (2026-12-11)

Petición posterior: usar en `new` el balance aprobado de la segunda exportación con micro. `new` y `finish` ahora usan `integrated` por defecto. Canción −32,36565247 dB a 5 s; pastilla 0 dB con EQ A básica; micro −3 dB sin plugins, centrado, MonitorDisk, desarmado; Master fader 0 dB y Trim +11 dB por API Lua oficial. Ese Trim sustituye la ganancia global del WAV aprobado: no repetirla al exportar. No añadir el −0,3 dB de featured. Sin compresión, reverb ni limitador adicionales. Conserva basic/professional/featured explícitos sin cambios; no modificar sesiones existentes. No incluir medios ni automatización privada. Los niveles iniciales no garantizan picos ni balance para otras tomas; validar el archivo final. Esta sección sustituye el predeterminado basic y el fader micro −∞ para integrated.

Validación de integrated: 23 pruebas pasadas en la suite completa, compilación Python y `git diff --check` correctos; logs privados. Prueba real de creación por Lua, niveles guardados y pistas vacías verificados.

## 17. Continuidad de mezcla, exportación y pruebas (2026-12-12)

- Estado vigente: `integrated` sigue siendo el predeterminado para sesiones nuevas (sección 16). Los apartados históricos que describen `basic` como predeterminado no prevalecen. No convertir ajustes particulares de una toma en nuevos valores de plantilla sin petición explícita.
- Antes de modificar una sesión personal, leer `private/CONTEXTO_ACTUAL.md` y los informes allí referidos. Contienen balance aplicado, mediciones, respaldos y límites de verificación. Mantener nombres, rutas y resultados privados fuera de README/AGENTS públicos. Preservar playlists de pastilla y micrófono emparejadas, incluidas las inactivas, fuentes, regiones, posiciones, rango, tempo, conexiones y estados de plugins.
- Formato **BajoQuinto_Reels_Professional** instalado localmente por petición expresa: WAV PCM24/48 kHz, TPDF, sin normalización, limitador de exportación ni recorte de silencios. Instalación con Ardour cerrado, respaldo y validación de XML/bytes. Esto actualiza el estado histórico «no instalado» para PCM24; PCM16 sigue disponible solo en el repositorio. No afirmar selección GUI ni compatibilidad Edits verificadas. No es un preset completo: Master L/R y rango se eligen aparte. No aplicar otra ganancia histórica ni dither doble al exportar una sesión ya ajustada.
- Preferencia explícita del usuario: **no dejar sesiones de prueba en proyectos recientes**. Se limpiaron las entradas identificadas, sin borrar archivos de audio ni sesiones. Para futuros ensayos, preferir una configuración aislada mediante un mecanismo comprobado; si no es viable, registrar las entradas introducidas y limpiarlas selectivamente al terminar. No tocar el archivo `recent` con Ardour abierto; guardar respaldo fechado, preservar entradas legítimas y escribir atómicamente. No restaurar indiscriminadamente una lista anterior ni eliminar sesiones por coincidencia genérica de nombre. La prevención automática aún no está implementada en tests/CLI.
- Los renderizados de verificación pueden diferir de una exportación final del usuario: medir el WAV entregable. No prometer calidad por métricas, no forzar LUFS ni activar compresores/limitadores en bypass sin evidencia. La calibración guardada no demuestra calibración física de cada entrada.
- Esta actualización es documental; no altera configuración activa ni añade nuevas pruebas de audio. Mantener separados la última regresión de 23 pruebas, las mediciones privadas y los pendientes físicos.


## 18. Pista vocal incluida (2026-12-13)

Por petición del usuario, `new` y `finish` crean cuatro pistas y Master en todos los perfiles: se añade `Voz` mono, centrada, seca, sin plugins, MonitorDisk, desarmada, fader provisional −12 dB y playlist independiente vacía. Comparte exactamente la entrada resuelta de `Microfono` (override, configuración o valor ALSA vigente); en JACK sin puerto ambas quedan desconectadas con aviso. No trasladar EQ de instrumento a voz ni imponer procesamiento sin escucha. Para una pasada vocal armar solo Voz; ambas pistas armadas capturan duplicados del mismo micro, no separación de fuentes. Conservar perfiles, niveles de las otras pistas, calibración y sesiones existentes. El Trim +11 dB de integrated permanece: comprobar picos y ajustar mezcla vocal. Recuperación: dejar Voz desarmada y silenciar sus tomas si no se usan. Señal física y escucha pendientes.

Verificación del 13 de diciembre: 23 pruebas de la suite completa pasadas, más una prueba adicional de entrada compartida (configuración, override y JACK desconectado). Incluye creación real en los cuatro perfiles y exportaciones Ardour PCM24/16. El intento inicial dentro del aislamiento falló en cinco pruebas de creación; la repetición fuera de él pasó. Logs privados. Se usó `XDG_CONFIG_HOME` temporal, comprobando creación de configuración aislada y bytes de configuración personal intactos, incluidos recientes. Compilación Python y `git diff --check` correctos. No se verificó señal física ni escucha vocal.


## 19. Cinco pistas para dos voces (2026-12-18)

Petición vigente: `new` y `finish` crean cinco pistas más Master en todos los perfiles: `Cancion_Original`, `Bajo_Quinto`, `Microfono`, `Voz` (principal, nombre conservado) y `Voz_Segunda`. Esta sección sustituye el total de cuatro pistas de la sección 18. Se conservan el perfil predeterminado integrated, niveles y plugins previos y acompañamiento a 5 s. La segunda voz replica únicamente los ajustes iniciales de la primera: mono centrada, fader provisional −12 dB, seca sin plugins, MonitorDisk, desarmada y playlist propia vacía. Ambas comparten la entrada resuelta de Microfono, incluido override y JACK desconectado; grabarlas por turnos. No copiar medios, automatización ni ajustes particulares del proyecto de referencia. La revisión de EQ vocal fue de estado, no de escucha; no afirmar ecualización validada ni aplicar EQ de instrumento a voces.

README y LEEME explican las cuatro combinaciones de mezcla mediante silencios manuales y exportación Master L/R; no se implementan cuatro exportaciones automáticas. Desarmar no silencia tomas previas. Mantener rango/marcas y nombres nuevos, validar cada WAV y no sumar otra vez la ganancia de Master. Recuperación: dejar segunda voz desarmada y silenciada. Las sesiones existentes, preferencias y calibración no se modifican.

Verificación del 18 de diciembre: **24 pruebas pasadas** en la suite completa, incluida creación real de cinco pistas en los cuatro perfiles, entradas ALSA/JACK, playlists vocales independientes, niveles previos, importación a 5 s, Unicode/no sobrescritura y exportaciones Ardour PCM24/16. Compilación Python y `git diff --check` correctos. La ejecución inicial falló en cinco pruebas de creación por el aislamiento del ejecutor; la repetición fuera de él pasó con `XDG_CONFIG_HOME` temporal y configuración personal intacta por comparación de hashes, incluidos recientes. Logs privados. Sin prueba física ni escucha vocal nueva.


## 20. EQ vocal inicial por referencia autorizada (2026-12-18)

El usuario autoriza utilizar las grabaciones actuales para proponer EQ vocal norteña y confirma incluirla también en `studio new`. `new`/`finish` añaden ACE EQ activa a las dos voces en todos los perfiles mediante `src/vocal_eq.lua`, antes del fader, controles verificados y automatización Off. Principal: 500 Hz/−1,5 dB/ancho ACE 1,2 y 2500 Hz/+1 dB/ancho 1. Segunda: 350 Hz/−1,5 dB/ancho 1,2; 600 Hz/−1 dB/ancho 1; 2500 Hz/+0,5 dB/ancho 1. Resto plano y ganancia interna 0 dB. Se conservan faders, ruteo, perfiles y procesamiento del instrumento. Esto sustituye la ausencia de plugins vocales de la sección 19; la captura continúa seca. No añadir HPF, compresión, reverb o de-esser por género sin evidencia.

Se usa copia independiente del estado más reciente para análisis y comparación A/B; no escribir ni recuperar autoguardados sobre la sesión original automáticamente. Datos y grabaciones en private, fuera de Git. La EQ es una propuesta conservadora basada en análisis técnico, pendiente de escucha del usuario; no declarar calidad ni adecuación universal por métricas. Recuperación: bypass de ACE en las voces, sin mover tomas ni alterar sus ganancias. Mantener el nivel equivalente al comparar y validar cada exportación.

Verificación de EQ vocal: **24 pruebas pasadas** en la regresión completa, incluida EQ activa y controles guardados en los cuatro perfiles, automatización Off, captura mono, niveles anteriores y exportaciones reales. Se usó configuración temporal y los hashes personales quedaron intactos. Se renderizó comparación A/B autorizada en copia independiente, con igual duración y sonoridad integrada equivalente, PCM24/48 kHz y margen de pico. Reapertura de la copia comprobada por exportación oficial; la comparación bit a bit difería por menos de −156 dBFS, dentro de la tolerancia float documentada. Compilación Python y `git diff --check` correctos. Sin escucha auditiva del asistente; aprobación de timbre pendiente del usuario. Logs y mediciones específicos permanecen privados.

## 21. Escenas de escucha y exportación (2026-12-19)

Por petición del usuario, `new`/`finish` añaden escenas nativas **1 GRABAR** y **2 EXPORTAR REEL** mediante `src/mixer_scenes.lua`. Se conserva el perfil elegido y su estado inicial activo. GRABAR captura ese estado sin armar pistas automáticamente; el usuario puede guardar su balance de escucha allí. EXPORTAR REEL conserva los niveles del perfil y recupera solo acompañamiento, bajo quinto y micro al Master, sin solos, desarmado y MonitorDisk; ambas voces silenciadas. En perfiles cuyo micro empieza a −∞, la escena conserva ese nivel. No sumar ganancias históricas ni trasladar ajustes particulares a plantillas.

Las escenas no guardan bypass/cadena de plugins, playlists, rango ni formato. No son exportación automática. Al recuperar una escena se restauran controles de plugins, armado y monitorización; hacerlo detenido y comprobar automatización. La creación rechaza escenas 1/2 ocupadas y automatización activa en los controles que debe modificar, sin sobrescribirlas. `new`/`finish` no modifican sesiones existentes y no se añade un comando genérico de edición de sesiones personales.

Para la incorporación expresamente solicitada a una sesión existente: consultar contexto privado, trabajar en copia, generar escenas mediante Lua oficial y verificar recuperación tras reabrir. La carga/guardado headless puede cambiar metadatos ajenos; transferir solo el bloque de escenas oficialmente generado y el contador de IDs cuando sea necesario, comprobando IDs de controles de pistas y conservación del resto. Excluir controles internos ajenos a esas pistas. Aplicar con Ardour cerrado, respaldo fechado, comprobación de hashes y reemplazo atómico. Medir un render antes de considerar adecuados los niveles: una toma distinta puede necesitar menos ganancia de Master; guardar el ajuste solo en su escena de exportación, conservando GRABAR y el estado activo. Informes y respaldos personales en private, fuera de Git.

Verificación: **24 pruebas pasadas**, incluidas escenas en los cuatro perfiles, recuperación real de fader/Trim/silencios y rechazo de sobrescritura, más exportaciones Ardour. Compilación Python y `git diff --check` correctos. Configuración aislada, preferencias y recientes personales intactos. Incorporación autorizada validada en copia con render medido, respaldo y conservación del resto del estado/archivos originales; detalles privados. Primera prueba aislada fallida conservada en logs; repetición fuera del aislamiento correcta. Pendientes GUI, escucha y teléfono; no certificar calidad por niveles de plantilla.
