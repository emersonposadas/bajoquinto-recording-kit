# BajoQuintoStudio

Automatización local para preparar grabaciones de bajo quinto en Ardour.

## Uso

Con `studio` en PATH, desde el directorio donde quieras crear el proyecto:

```bash
studio new 'URL_AUTORIZADA' --name 'Mi canción'
studio new '/ruta/al/audio.wav' --name 'Prueba local'
studio finish '/ruta/al/proyecto'
```

`new` rechaza destinos existentes y conserva la fuente. Prepara WAV float de 32 bits a 48 kHz y crea una sesión nueva con cinco pistas y Master. Importa el acompañamiento a 5 s con el balance `integrated` aprobado, sin efectos en la canción. El instrumento incluye ACE EQ y monitorización de disco; activar Direct Monitor físicamente para escuchar el instrumento al grabar. `finish` completa una carpeta preparada solo si no existe `session/`. No sobrescribir grabaciones originales.

Requiere Python 3, FFmpeg/ffprobe, yt-dlp y las utilidades Ardour 9 `ardour9-new_session` y `ardour9-lua`, además de ACE EQ. La importación admite XML 7003. Comprobar compatibilidad en el entorno de destino.

Las descargas deben estar autorizadas. Se usan cookies de Firefox por defecto; opciones: `--cookies-from-browser PERFIL` o `--no-cookies`. Se conserva `--remote-components ejs:npm`. No se registran cookies ni salida de yt-dlp.

## Balance predeterminado aprobado: `integrated`

`studio new` y `studio finish` usan ahora `integrated` sin necesidad de opciones. Reproduce el balance de la segunda prueba aprobada con pastilla y micrófono, incluyendo la ganancia global que antes se añadía al WAV:

| Control | Valor inicial |
|---|---|
| Cancion_Original | −32,37 dB, a 5 s, sin efectos |
| Bajo_Quinto | 0 dB, EQ A básica activa |
| Microfono | −3 dB, mono centrado, sin plugins, desarmado, MonitorDisk |
| Voz (principal) | −12 dB provisional, mono centrada, ACE EQ vocal activa, desarmada, MonitorDisk |
| Voz_Segunda | −12 dB provisional, mono centrada, ACE EQ vocal activa, desarmada, MonitorDisk |
| Master | Fader 0 dB, **Trim +11 dB**, sin limitador ni otros plugins |

No sumar otra vez +11 dB al exportar ni aplicar la atenuación −0,3 dB específica de `featured`. La ganancia del Master no altera los archivos capturados ni Direct Monitor. Mantener el rango explícito y exportar PCM24/48 kHz con TPDF una sola vez. La sonoridad y el techo de la prueba aprobada corresponden a aquella toma: con otra interpretación/canción comprobar picos y el WAV final; este perfil no limita ni normaliza automáticamente.

La plantilla no contiene audio, automatizaciones ni nombres de proyectos personales. Para recuperar los puntos de partida anteriores, seleccionar `--profile basic`, `--profile professional` o `--profile featured`; conservan sus balances y también incluyen Voz y Voz_Segunda. Las sesiones ya creadas no se modifican. Para grabar el micro solo hace falta armar su pista; para excluir una toma previa de la mezcla, silenciarla.

Verificación de `integrated`: **23 pruebas pasadas** en la regresión completa, incluida creación real sin `--profile`, ganancias guardadas, micrófono desarmado, ausencia de medios heredados y exportaciones Ardour de regresión. Compilación Python y `git diff --check` correctos. Los ensayos usaron sesiones temporales; no certifican el resultado acústico de una toma nueva.

## Escenas para grabar y exportar

`studio new` y `studio finish` crean dos escenas nativas en el Mezclador de Ardour:

| Escena | Qué recupera |
|---|---|
| 1 — GRABAR | Estado inicial del perfil elegido, incluidos faders y Trim. No arma pistas automáticamente. |
| 2 — EXPORTAR REEL | Balance del mismo perfil, acompañamiento + bajo quinto + micro al Master; las voces silenciadas, sin solos, pistas desarmadas y MonitorDisk. |

Con el transporte detenido, pulsar el **número** de la escena. Para personalizar la escucha, recuperar GRABAR, ajustar niveles y usar clic derecho sobre su número → **Store / Guardar**; guardar también la sesión. Al terminar la toma, pulsar EXPORTAR REEL. Los niveles se sustituyen, no se suman: en `integrated` se recupera Trim +11 dB una sola vez. Los otros perfiles conservan sus propios niveles; en basic/professional/featured el micro sigue inicialmente a −∞. Ajustar su aporte y guardar EXPORTAR REEL si se quiere incluirlo audible.

Las escenas no son presets de formato ni exportan automáticamente. Seleccionar **BajoQuinto_Reels_Professional**, **Master L/R**, rango con marcas y cola, y nombre nuevo; validar el WAV. Para incluir voces, quitar sus silencios, equilibrar y guardar otra escena. Comprobar que micro y pastilla contienen la misma interpretación.

Las [escenas de Ardour](https://manual.ardour.org/mixing/mixer-scenes/) guardan también controles de plugins, panorama, mute/solo, armado y monitorización. No guardan cadenas ni bypass de insertos, playlists, rango o formato. Recuperar una escena puede rearmar pistas si se guardaron armadas; hacerlo con transporte detenido. La automatización puede impedir o reemplazar niveles recuperados: comprobarla antes de exportar. No cambian la ganancia física ni Direct Monitor.

La creación deja activo el estado inicial: no cambia la mezcla al añadir las escenas. Se usa `src/mixer_scenes.lua` con la API oficial; rechaza escenas 1/2 ocupadas y automatización activa en los controles que necesita cambiar, conserva la carpeta parcial ante fallo y valida el resultado guardado. No ejecutar ese Lua sobre sesiones personales: `new`/`finish` siguen rechazando destinos existentes. Las incorporaciones a sesiones existentes requieren copia independiente, comprobación de IDs, respaldo y Ardour cerrado. Datos particulares fuera de Git.

Recuperación: pulsar GRABAR; para quitar las escenas, clic derecho → Clear / Limpiar en cada número, sin borrar medios. Eliminar una escena no restaura sus controles. Ante una modificación externa de una sesión existente, restaurar únicamente el respaldo identificado, con Ardour cerrado y conservando antes el estado más reciente.

Verificación del 19 de diciembre: **24 pruebas pasadas**. Incluye escenas persistidas en los cuatro perfiles, recuperación real de niveles/Trim/silencios mediante Lua y rechazo de sobrescritura, además de las exportaciones Ardour de regresión. Compilación Python y `git diff --check` correctos. Ensayos con configuración temporal; configuración personal y recientes idénticos al terminar. La primera prueba sintética falló dentro del aislamiento y se repitió correctamente fuera de él; logs privados. Recuperación y render de una copia autorizada comprobados; GUI, escucha y teléfono pendientes. El nivel adecuado de cada nueva toma sigue requiriendo medición.

## Configuración privada

Copiar `config/routing.example.json` a `config/routing.json` y escribir el nombre real del puerto de instrumento del backend realmente utilizado (ALSA directo actualmente) y las dos salidas físicas L/R en `master_outputs`. Este archivo se excluye de Git. También se puede seleccionar un archivo privado con `STUDIO_ROUTING_CONFIG`. Confirmar señal y salidas en Ardour antes de grabar; guardar un nombre de puerto no verifica hardware ni latencia.

No publicar contexto personal, inventarios del equipo, sesiones, medios, informes, logs ni respaldos. Mantenerlos fuera del repositorio o en `private/`. Los patrones de exclusión no eliminan datos ya publicados.

## Verificación y límites

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas de integración requieren las dependencias de audio y Ardour. No certifican escucha, calibración, XRUNs ni sincronía visual. Los comandos `diagnose`, `validate`, `sync` (marcas manuales) y `export-wav` están implementados; véase el estado y los límites más abajo. No se automatiza la publicación en Instagram.

## Plantilla básica alternativa: `--profile basic`

La plantilla se genera mediante los scripts Lua y el ruteo de la sesión nueva; no copia una sesión grabada. También se aplica con `studio finish`.

- Cinco pistas y Master; playlists de instrumento, micrófono y ambas voces vacías, sin tomas anteriores.
- Acompañamiento a −12,10 dB, sin efectos, situado a 5 s; se conserva el prerrollo de la herramienta.
- Instrumento mono, centrado, fader 0 dB. ACE EQ activo antes del fader: 70 Hz/−2 dB, 300 Hz/−1,5 dB (ancho 1,2), 1000 Hz/0 dB, 1800 Hz/+1,5 dB (ancho 1,2), 6000 Hz/0 dB, 7500 Hz/−1 dB; ganancia interna −1 dB.
- Las cinco pistas salen exclusivamente al Master; Master estéreo a las dos salidas de la configuración privada, sin salidas adicionales al audio integrado.
- Monitorizar disco en el instrumento para escuchar las tomas; escucha de entrada mediante Direct Monitor físico. No cambia preferencias globales ni controles de la interfaz.
- La ganancia analógica y el volumen de auriculares no forman parte de la plantilla. Comprobar picos de entrada entre −12 y −6 dBFS con los rasgueos más fuertes.

La plantilla básica se conserva como alternativa explícita; `integrated` es el predeterminado. La variante `--profile professional` es independiente y solo se aplica al crear sesiones nuevas. Los perfiles de formato están en `presets/`; la CLI no los instala automáticamente. El formato PCM24 se instaló localmente por petición expresa el 12 de diciembre de 2026; véase «Exportación y validación». La ruta ALSA no ejecuta PipeWire ni aplica compensación adicional. No se modifican sesiones existentes.

Verificación de esta implementación: pasaron las pruebas de integración con fuentes sintéticas mono a 44,1 kHz y estéreo a 48 kHz, nombres Unicode, conservación del audio, ausencia de sobrescritura, EQ, monitorización de disco y conexiones exclusivas al Master con salida L/R. No se realizó una nueva prueba física de grabación ni de exportación audiovisual.

## Voz incluida en proyectos nuevos

`studio new` y `studio finish` crean automáticamente **Voz** (principal) y **Voz_Segunda**, completando cinco pistas más Master en todos los perfiles. Cada voz usa exactamente la misma entrada que `Microfono`, incluida la selección por `--mic-input` o configuración privada. En JACK sin entrada configurada, el micrófono y ambas voces quedan desconectados con aviso.

Cada pista vocal es mono, centrada, con playlist propia vacía, salida al Master, MonitorDisk y armado desactivado. Captura seca y ACE EQ vocal suave antes del fader, distinta de la EQ del bajo quinto; sin añadir compresión o reverb. Su fader comienza a **−12 dB**, como margen provisional de reproducción; no atenúa la grabación ni garantiza un techo de pico. `integrated` conserva su Trim de Master +11 dB; ajustar el balance vocal y medir la mezcla final.

Para grabar una voz sobre el acompañamiento y el bajo quinto ya grabado:

1. Colocar el mismo micrófono para la voz y ajustar su ganancia física cantando el pasaje más fuerte, dejando margen en la entrada. Usar auriculares y Direct Monitor; mantener MonitorDisk para evitar doble monitorización.
2. Armar solo `Voz` o solo `Voz_Segunda`; dejar la otra voz, `Microfono`, `Bajo_Quinto` y acompañamiento desarmados. Las tomas previas siguen reproduciéndose; silenciar las que no deban sonar.
3. Grabar, desarmar la voz elegida y ajustar su fader escuchando la mezcla. Revisar picos de Master y validar el WAV exportado. Comparar la EQ vocal con bypass a igual volumen y ajustarla según la toma real; la dinámica queda sin procesar.

Armar `Microfono`, `Voz` y `Voz_Segunda` simultáneamente graba copias de la misma entrada: un único micrófono no separa voz e instrumento si se interpretan juntos. Para pistas separadas, grabar cada voz en su propia pasada. No se aplican offsets ni cambios de posición.

Solo afecta a proyectos nuevos; no añade pistas a sesiones existentes. Para prescindir de la voz, dejarla desarmada y silenciarla si contiene tomas. No altera niveles ni plugins de las otras pistas. La comprobación física de señal y la escucha vocal siguen pendientes.


Verificación del 13 de diciembre: 23 pruebas de la suite completa pasadas, más una prueba adicional de entrada compartida (configuración, override y JACK desconectado). Incluye creación real en los cuatro perfiles y exportaciones Ardour PCM24/16. El intento inicial dentro del aislamiento falló en cinco pruebas de creación; la repetición fuera de él pasó. Logs privados. Se usó `XDG_CONFIG_HOME` temporal, comprobando creación de configuración aislada y bytes de configuración personal intactos, incluidos recientes. Compilación Python y `git diff --check` correctos. No se verificó señal física ni escucha vocal.

## EQ vocal inicial para norteño

Por petición del usuario, `new` y `finish` añaden **ACE EQ activa** a las dos voces en todos los perfiles. Se tomó como referencia un análisis local de las grabaciones autorizadas y se preparó una comparación A/B en una copia independiente. Son ajustes suaves propuestos para conservar cuerpo y mejorar claridad; **no un preset norteño universal ni una mejora confirmada por escucha**. No cambian los faders vocales, el Master, la EQ del instrumento ni la captura seca.

| Control ACE EQ | Voz principal | Segunda voz |
|---|---|---|
| Banda 1 | 500 Hz, −1,5 dB, ancho 1,2 | 350 Hz, −1,5 dB, ancho 1,2 |
| Banda 2 | 1000 Hz, 0 dB, ancho 1 | 600 Hz, −1 dB, ancho 1 |
| Banda 3 | 2500 Hz, +1 dB, ancho 1 | 2500 Hz, +0,5 dB, ancho 1 |
| Banda 4 y shelves | Planos, 0 dB | Planos, 0 dB |
| Ganancia interna | 0 dB | 0 dB |

«Ancho» es el control Bandwidth de ACE; no se etiqueta como Q. Inserto y Enable interno activos, automatización Off, antes del fader. No se añaden HPF, de-esser, compresión ni reverb sin evidencia de necesidad. Los controles e identificador se contrastan con los metadatos LV2 instalados; si falta el plugin o un control, la creación falla conservando la carpeta parcial.

Escuchar primero en contexto con el quinto, luego con ambas voces y acompañamiento, y comparar con bypass a volumen equivalente. Conservar el carácter vocal; reducir el realce de presencia si resulta áspero y revisar los recortes si pierde cuerpo. Estos son criterios de escucha, no defectos certificados por el análisis espectral. Medir el WAV final de cada combinación. Para recuperar las voces secas anteriores, poner su ACE EQ en bypass; no cambiar el resto de la mezcla ni eliminar tomas. Las sesiones existentes no reciben cambios automáticos.

Verificación de EQ vocal: **24 pruebas pasadas** en la regresión completa, incluida EQ activa y controles guardados en los cuatro perfiles, automatización Off, captura mono, niveles anteriores y exportaciones reales. Se usó configuración temporal y los hashes personales quedaron intactos. Se renderizó comparación A/B autorizada en copia independiente, con igual duración y sonoridad integrada equivalente, PCM24/48 kHz y margen de pico. Reapertura de la copia comprobada por exportación oficial; la comparación bit a bit difería por menos de −156 dBFS, dentro de la tolerancia float documentada. Compilación Python y `git diff --check` correctos. Sin escucha auditiva del asistente; aprobación de timbre pendiente del usuario. Logs y mediciones específicos permanecen privados.

## Cinco pistas y cuatro combinaciones de exportación

Actualización del 18 de diciembre de 2026: se conserva la primera voz como `Voz` y se añade `Voz_Segunda` en `new` y `finish`. No cambian el balance `integrated` predeterminado, la EQ del instrumento, los niveles anteriores, los cinco segundos iniciales ni las sesiones existentes. Las dos voces empiezan con fader provisional −12 dB y ACE EQ vocal suave, añadida por la petición posterior de usar las grabaciones actuales como referencia. No se copia automatización ni medios personales. Los parámetros públicos se describen abajo; la revisión técnica no sustituye la escucha de cada cantante y toma.

Para exportar, elegir **Master L/R**, quitar solos y silenciar las pistas excluidas. Desarmar solo impide grabar; no silencia audio ya grabado.

| Mezcla | Pistas que deben sonar |
|---|---|
| Bajo quinto y pista | Bajo_Quinto + Microfono* + Cancion_Original |
| Bajo quinto y primera voz | Bajo_Quinto + Microfono* + Voz |
| Bajo quinto y dos voces | Bajo_Quinto + Microfono* + Voz + Voz_Segunda |
| Bajo quinto, pista y dos voces | Las cinco pistas* |

*Incluir `Microfono` solo si contiene la toma acústica del bajo quinto que se desea mezclar; si contiene otra fuente o no se necesita, silenciarlo. Revisar la pareja de tomas del instrumento. Estas combinaciones son una selección manual de pistas, no cuatro presets de exportación automáticos. Mantener el mismo rango y marcas cuando se necesiten versiones alineadas, usar nombres nuevos y validar cada WAV: sumar voces puede elevar el pico del Master. No sumar de nuevo el Trim +11 dB ni aplicar ganancias históricas al exportar.

Recuperación sin borrar tomas: dejar `Voz_Segunda` desarmada y silenciada para volver al flujo de una voz. Ningún perfil modifica sesiones existentes. La comprobación de EQ por escucha, señal física y reproducción en Edits queda pendiente.

Verificación del 18 de diciembre: **24 pruebas pasadas** en la suite completa, incluida creación real de cinco pistas en los cuatro perfiles, entradas ALSA/JACK, playlists vocales independientes, niveles previos, importación a 5 s, Unicode/no sobrescritura y exportaciones Ardour PCM24/16. Compilación Python y `git diff --check` correctos. La ejecución inicial falló en cinco pruebas de creación por el aislamiento del ejecutor; la repetición fuera de él pasó con `XDG_CONFIG_HOME` temporal y configuración personal intacta por comparación de hashes, incluidos recientes. Logs privados. Sin prueba física ni escucha vocal nueva.

## Micrófono incluido: grabación opcional en Input 2

`studio new` y `studio finish` crean siempre `Cancion_Original`, `Bajo_Quinto`, `Microfono`, `Voz` y `Voz_Segunda`, con cualquiera de los perfiles. No hace falta una opción adicional:

```bash
studio new '/ruta/audio propio.wav' --name 'Toma con micro'
studio finish '/ruta/carpeta preparada'
```

**Para usar el micrófono:** activar el botón de armado de grabación de `Microfono` junto al de `Bajo_Quinto`. **Para grabar solo la EMG:** dejar `Microfono` desarmado. El armado decide qué pista graba; el fader decide cuánto aporta a la reproducción y mezcla. La pista nueva empieza desarmada, mono, centrada, sin plugins, con MonitorDisk, salida al Master y fader **−3 dB en integrated** (**−∞ en los otros perfiles**). Ajustar ese fader para escuchar la toma o incorporarla a la mezcla; no reduce la captura seca ni el Direct Monitor físico. Desarmar una pista con tomas anteriores no silencia su reproducción: bajarla o silenciarla si no debe sonar.

La entrada se elige en este orden: `--mic-input PUERTO`, campo opcional `microphone_input` de la configuración privada, o `system:capture_2` en ALSA (Input 2 solicitado). Confirmar su correspondencia física y señal en Ardour antes de grabar. No se inventan nombres JACK: sin puerto explícito/configurado, se crea la pista desconectada y se muestra aviso para seleccionarlo manualmente. El puerto debe ser distinto del instrumento. No se cambia configuración privada, backend ni calibración. Se conserva el perfil elegido y el acompañamiento a 5 s.

Actualización del flujo predeterminado: **22 pruebas pasadas**, incluida creación sin `--mic-input`, los tres perfiles, configuración/override del puerto y exportaciones reales Ardour. Compilación Python y `git diff --check` correctos. La señal física sigue pendiente de comprobación.

### Grabación y mezcla de las dos señales

1. Conectar el micrófono al conector de micrófono de Input 2 con el cable apropiado. Confirmar modelo y requisitos antes de activar 48 V; algunas interfaces conmutan phantom por grupos. La recomendación anterior de phantom apagado para la EMG no sustituye los requisitos del micrófono. Consultar [Focusrite sobre alimentación phantom](https://support.focusrite.com/hc/en-gb/articles/206675029-Using-condenser-and-dynamic-mics-simultaneously).
2. Ajustar por separado las ganancias físicas con una interpretación fuerte, dejando margen, aproximadamente −12 a −6 dBFS. Usar auriculares para no grabar el acompañamiento por altavoces. Mantener escucha por hardware y evitar duplicarla con monitorización de entrada de Ardour; comprobar que Direct Monitor incluye ambas entradas. Véase [monitorización en Ardour](https://manual.ardour.org/recording/monitoring/).
3. Armar **Bajo_Quinto y Microfono**, dejar el acompañamiento desarmado y grabar ambas con el mismo transporte. Conservar los golpes iniciales/finales y posiciones. Hacer una prueba corta y escuchar cada pista por separado; subir el fader del micro para escuchar su reproducción.
4. Partir del balance aprobado; para evaluar de nuevo su aporte, bajar el micro a −∞ y subirlo gradualmente. Si recoge el mismo instrumento, usarlo inicialmente para aportar sonido acústico. Escuchar la suma en mono: si pierde cuerpo o suena hueca, probar otra colocación y comparar la polaridad del micro. Invertir polaridad no corrige cualquier retardo; no desplazar tomas ni copiar la calibración para compensar la distancia acústica. Cualquier ajuste temporal posterior requiere comparación en una copia, conservando originales y marcas.
5. No copiar automáticamente la EQ de la EMG al micro. Ajustar EQ, compresión y proporción según escucha; no hay porcentaje universal. Si el micrófono recoge voz u otra fuente, equilibrarlo como fuente independiente. Al sumar otra pista revisar picos y reducción del limitador: especialmente en `featured`, reducir su ganancia previa si trabaja continuamente. Conservar Master a 0 dB de partida y medir una exportación nueva con `studio validate`.

La exportación continúa siendo Master estéreo, con el mismo rango y marcas. No requiere otra frecuencia ni cambiar buffer por sí solo; evaluar cambios solo ante fallos reales. Para volver al balance original bajar el micro a −∞ o silenciarlo; sus tomas se conservan.

### Sesiones existentes

La CLI no les añade pistas. Guardar y respaldar la sesión completa; en Ardour añadir manualmente una **pista de audio mono** llamada `Microfono`, seleccionar exclusivamente Input 2, enviarla al Master y centrarla. Dejarla sin plugins, elegir MonitorDisk y bajar su fader antes de comparar. No ejecutar los scripts Lua sobre una sesión existente ni usar `finish` si ya contiene `session/`. Los niveles, efectos y tomas existentes se conservan.

Verificación del 11 de diciembre de 2026: **21 pruebas pasadas** en la regresión completa, incluida creación real del micrófono con los tres perfiles, panorama centrado, MonitorDisk, entrada independiente, salida al Master y no sobrescritura; compilación Python y `git diff --check` correctos. La ejecución aislada falló al crear sesiones Ardour; se repitió fuera del aislamiento. Se corrigió además un fixture ALSA incompleto antes de la regresión final; logs privados. Pendientes señal física, escucha de fase/posición y grabación simultánea real con el micrófono del usuario.

## Calibración local de grabación — ALSA directo

Estado comunicado por el usuario: Ardour utiliza ALSA directo y realiza automáticamente su calibración de latencia. No se conocen todavía los valores efectivos de frecuencia, período, número de períodos ni compensación en muestras. Mantener la configuración que funciona; 48 kHz y 256 muestras (512 si hay XRUNs) son objetivos iniciales, no mediciones. La duración de un período es N × 1000 / Fs ms; a 48 kHz y 256 muestras son 5,33 ms. Dos períodos equivalen a 10,67 ms, no a una medición de latencia física. Direct Monitor evita el recorrido por el DAW, con latencia perceptiva mínima.

**Implementado:** `studio calibration` consulta ajustes ALSA guardados; no certifica el motor activo. `--apply` en ALSA devuelve error sin cambios: la calibración corresponde a Ardour. `new` y `finish` no llaman a PipeWire en ALSA ni necesitan su perfil. Un backend ausente o desconocido se rechaza; los perfiles legacy se conservan sin migrarlos. La alternativa JACK exige `backend: "JACK"`; su aplicación solo ocurre por petición explícita mediante `calibration --apply`. La creación ya no reaplica ajustes JACK automáticamente.

La auditoría inicial no encontró PCM activos legibles: frecuencia, buffer, períodos y latencia efectivos quedan sin verificar. Los ajustes persistidos se inspeccionaron localmente y no se publican. No se sobrescribió la calibración nativa. Si cambia dispositivo, frecuencia o buffer, verificar en Ardour si procede recalibrar; no trasladar offsets entre backends.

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

## Criterios de mezcla y exportación para reels

Objetivo: destacar la ejecución del bajo quinto con EMG activa sobre una canción norteña ya masterizada. Sin compras de hardware ni cambios de sistema innecesarios; micrófono adicional opcional. Mantener captura seca, mono, centrada; acompañamiento estéreo a 5 s; Direct Monitor y ganancia física con picos −12 a −6 dBFS. No modificar la plantilla vigente hasta probar una variante independiente.

| Etapa | Punto de partida propuesto (no preset validado) |
|---|---|
| EQ del instrumento | Conservar ACE EQ vigente como referencia. Variante: HPF 35 Hz/12 dB por octava si necesario; 70 Hz −1 dB, 300 Hz −1,5 dB, 1,8 kHz +1,5 dB, 3,5 kHz +1 dB, 6 kHz +0,5 dB, 7,5 kHz −1 dB. Comprobar tipos de filtro y parámetros reales; usar bandas adicionales solo si están disponibles. |
| Acompañamiento | −12,10 dB inicial; ajustar por canción. EQ complementaria opcional: probar −1,5 dB a 1,8 kHz y −1 dB a 3,5 kHz, sin compresión adicional por defecto. |
| Compresión del instrumento | 2:1, ataque 25 ms, release 100 ms, knee suave; threshold ajustado a 2–3 dB de reducción en golpes fuertes. Comparar a igualdad de volumen. |
| Reverb | Opcional, sala pequeña, 0,7 s, pre-delay 15 ms, wet orientativo 5–7 %; preferir bus estéreo si se usa. |
| Master | Ajustar ganancia antes del limitador true peak si está disponible; techo −1 dBTP, reducción ocasional 0–2 dB; medidor posterior. Verificar el archivo final. |
| Sonoridad | −13 LUFS-I como referencia, intervalo −14 a −12; no es requisito oficial de Instagram ni motivo para destruir dinámica. Medir el rango musical sin marcas. |
| Exportación | Perfil propuesto `BajoQuinto_Reels_Professional`: WAV PCM 24-bit, 48 kHz, estéreo Master L/R, TPDF si disponible y apropiado, sin normalización, trim automático, remuestreo innecesario ni time stretch. Alternativa PCM16 si Edits no acepta PCM24. |

Conservar `mix_sync.wav` con prerrollo y marcas iniciales/finales; opcional `reference_sync.wav` seco con mismo origen/rango y `mix_master.wav` limpio con offset documentado. Verificar compensación de plugins y que las marcas sigan audibles. En Edits alinear inicio y final, silenciar audio de cámara y recortar coordinadamente. No automatizar publicación.

`studio validate ARCHIVO.wav` implementa análisis no destructivo con ffprobe y FFmpeg (`ebur128=peak=true`), informe de codec, frecuencia, canales, bits, duración, LUFS-I, true peak, pico de muestras y posibles indicios de clipping; no afirmar ausencia de clipping histórico por una sola medición. Informar límites, errores y métricas no disponibles. Validar formato, rango y reproducción en Edits; probar mono, auriculares y teléfono; comparar con referencias autorizadas a igual sonoridad. Ninguna métrica certifica por sí sola el protagonismo del instrumento.

### Estado de implementación — 8 de diciembre de 2026

La auditoría y los logs están en `private/`, excluidos de Git. Se inspeccionaron herramientas, metadatos LV2, preferencias y datos ALSA disponibles sin abrir la interfaz. Las preferencias de Ardour se compararon con la auditoría inicial: sin cambios. No se instalaron paquetes ni se modificaron servicios, grabaciones o sesiones existentes.

```bash
studio diagnose --output private/auditoria-nueva.json
studio calibration
studio new '/ruta/audio propio.wav' --name 'Proyecto nuevo' --profile professional
studio finish '/ruta/carpeta preparada' --profile professional
studio validate '/ruta/mix_sync.wav'
studio validate '/ruta/mix_sync.wav' --music 5 185 --json
```

Los tiempos de ejemplo deben sustituirse por los del material real. `diagnose` exige un archivo de informe nuevo; su contenido es privado. Los nombres ALSA de la configuración son conexiones solicitadas, no prueba de señal física. Confirmar puerto de entrada y Master L/R en Ardour antes de grabar.

### Variante profesional independiente

Se crea por Lua oficial, con la misma referencia a 5 s, faders iniciales y captura mono seca de la básica. Solo EQ A queda activa. Todos los procesadores añadidos quedan **en bypass**, incluso al elegir `professional`:

| Procesador | Implementación y límites |
|---|---|
| EQ A | ACE EQ vigente, conservada para comparación. |
| HPF B | x42 EQ mono: 35 Hz, resonancia 0,7; el plugin carga y guarda esos controles. No se certificó por medición la pendiente de 12 dB/oct. |
| EQ B | ACE EQ: shelves 70 Hz/−1 y 7500 Hz/−1 dB; bandas 300/−1,5, 1800/+1,5, 3500/+1 y 6000/+0,5 dB. Anchos 1,2 en 300/1800 y predeterminados en las otras dos. El ancho de ACE no se etiqueta como Q. |
| Compresor | ACE mono: 2:1, 25 ms, 100 ms, knee 4 dB y makeup 0. Threshold conserva el predeterminado del plugin; ajustarlo con una toma para obtener 2–3 dB solo en golpes fuertes. |
| Acompañamiento | ACE EQ opcional: 1800/−1,5 y 3500/−1 dB; sin compresor adicional. |
| Reverb | Dragonfly Room estéreo al final de la cadena: decay 0,7 s, predelay 15 ms, tamaño 8 m. Dry 100 %, early 3 %, late 4 % son controles independientes, **no** un wet total calibrado del 7 %. No hay bus de reverb adicional. |
| Master | LSP Limiter Stereo en modo declarado por el plugin «True Peak/24 bit», threshold equivalente a −1 dB, ganancias de entrada/salida unidad, boost y regulación automática desactivados, dither desactivado. |

Se contrastaron identificadores y controles con los TTL instalados y con el estado guardado por Ardour. Si falta un plugin o un control, la creación falla conservando la carpeta parcial; no se instala nada ni se sustituye silenciosamente. La variante requiere estos plugins además de las dependencias básicas.

Para comparar EQ B, desactivar A y activar B; añadir HPF solo si es necesario. Comparar a igual volumen, sin sumar A y B. Activar compresión/reverb únicamente tras escuchar la toma. El limitador está antes del fader de Master: usar su **Input gain** como ganancia previa y mantener el fader posterior a 0 dB. Buscar reducción ocasional de 0–2 dB y medir el archivo final; no subir ganancia automáticamente para alcanzar −13 LUFS-I. Conservar marcas audibles o una referencia seca de idéntico rango.

La prueba sintética activó el limitador y verificó true peak entre −2 y −0,9 dBTP según FFmpeg, con duración conservada. Esto no garantiza techo exacto para cualquier señal: validar cada exportación con objetivo ≤ −1 dBTP y reducir conservadoramente si lo supera. Falta comparar PDC, transitorios y reverb activa sobre una interpretación real.

### Perfil `featured`: instrumento destacado, aprobado por escucha

```bash
studio new '/ruta/audio propio.wav' --name 'Proyecto nuevo' --profile featured
studio finish '/ruta/carpeta preparada'
```

Disponible para sesiones nuevas: reproduce los ajustes de mezcla de la comparación B aprobada. `integrated` es ahora el predeterminado; `professional` conserva los extras en bypass. No convierte ni cambia sesiones existentes.

| Etapa | Estado inicial de `featured` |
|---|---|
| Acompañamiento | −21,32 dB; referencia a 5 s; EQ complementaria en bypass. |
| Instrumento | Mono, centrado, fader 0 dB, MonitorDisk, captura seca. |
| EQ A y HPF x42 | Insertos presentes, con **Enable interno en 0**. El indicador externo activo no significa que estén procesando. |
| EQ B | Activa, mismos parámetros de la tabla de la variante profesional. |
| Compresor | Activo: 2:1, 25/100 ms, knee 4 dB, makeup 0, threshold inicial 0 dB. Automatización **Off**, sin eventos heredados que devuelvan los controles a valores anteriores. No presupone reducción de ganancia. |
| Reverb | En bypass. |
| Master | Fader 0 dB; limitador activo, entrada aproximadamente +10 dB, salida 0 dB, techo configurado −1 dB, modo True Peak/24 bit, sin boost/ALR/dither. |

La comparación B incluía además **−0,3 dB de atenuación global al exportar**, fuera de la sesión. Para reproducir ese margen, exportar Master a float y usar `studio export-wav ORIGEN.wav DESTINO_NUEVO.wav --start INICIO --end FIN --gain-db -0.3`. No se añade esa atenuación al fader ni se aplica dos veces. Rango, duración y sonoridad deben medirse con la toma nueva.

Verificación del perfil (2026-12-09): **18 pruebas pasadas** en la suite completa, incluida creación real de `featured`, bypass interno, ganancias, automatización Off y ausencia de tomas heredadas.

Estos niveles reproducen una combinación elegida por escucha, no garantizan protagonismo ni un techo de pico en cualquier canción. La ganancia del Master no cambia el balance entre pistas. Ajustar acompañamiento y ganancia previa al limitador según el material; no perseguir sonoridad mediante compresión permanente. No copiar automatización, tomas ni datos privados a la plantilla.

### Exportación y validación

`presets/BajoQuinto_Reels_Professional.format` y la alternativa `_PCM16.format` usan la estructura de los formatos de la instalación inspeccionada: WAV, 48 kHz, PCM24/16, TPDF, sin normalización ni recorte de silencios.

**Actualización del 12 de diciembre de 2026:** se instaló localmente **BajoQuinto_Reels_Professional** (PCM24), con Ardour cerrado, respaldo de los formatos anteriores y comprobación del XML y de los bytes instalados. La alternativa PCM16 permanece en el repositorio. La selección en GUI y la compatibilidad con el teléfono siguen pendientes de comprobación; instalar el formato no certifica una exportación final.

1. En **Exportar → Formato**, seleccionar **BajoQuinto_Reels_Professional** en el selector inferior, no en «Preajuste» superior.
2. En **Canales**, elegir **Master L/R** estéreo. En **Intervalos de tiempo**, definir el rango con prerrollo, marcas y cola que corresponda.
3. Exportar a un archivo nuevo: WAV PCM24, 48 kHz, dither triangular, sin normalización ni recorte automático. Conservar la ganancia de la sesión ajustada; no añadir otra vez +11 dB ni la atenuación histórica de `featured`.
4. Medir el WAV final con `studio validate` y comprobar reproducción y sincronía en el destino. No volver a cuantizar con `export-wav` un WAV PCM24 que ya recibió dither.

El archivo `.format` guarda el formato, no el balance de mezcla, la selección de playlists, los canales ni el rango. Tampoco impone un techo de pico: la normalización y el limitador de exportación están desactivados. En otra instalación, detectar la carpeta real de formatos y copiar sin sobrescribir únicamente con Ardour cerrado y respaldo previo. Recuperación: retirar solo el archivo añadido, con Ardour cerrado; conservar los formatos originales.

La ruta CLI verificada para cuantización con TPDF parte de una mezcla Master estéreo exportada por Ardour a WAV float/48 kHz, sin dither. No pasarle un archivo entero ya cuantizado:

```bash
studio export-wav '/ruta/mix_float.wav' '/ruta/mix_sync.wav' --start 0 --end 190 --json
studio export-wav '/ruta/mix_float.wav' '/ruta/mix_sync_16.wav' --start 0 --end 190 --bits 16
```

`export-wav` rechaza destinos existentes; aplica TPDF una sola vez, no normaliza ni limita. `--gain-db -0.5` permite una atenuación explícita, sin compresión; la ganancia positiva se rechaza. Solo el rango solicitado se conserva, alineado a muestras: incluir prerrollo, marcas finales y cola. El informe devuelve el offset respecto al archivo float de origen. Para un máster musical limpio usar otro destino y otro rango, guardando ese offset; la referencia seca requiere render separado desde Ardour con idéntico origen/rango. No hay exportación automática de referencia seca ni reconocimiento de marcas.

`validate` mide con `astats` (pico de muestra y RMS aptos para float) y `ebur128=peak=true` (LUFS-I y true peak por sobremuestreo). `--music INICIO FIN` mide sonoridad musical separada del archivo completo; las comprobaciones de pico abarcan todo el archivo. Silencio, señales bajo la puerta EBU y métricas ausentes se indican, no se presentan como mediciones válidas. Las señales muy breves pueden no proporcionar LUFS-I. Un pico a escala es indicio, no prueba concluyente de clipping; tampoco demuestra ausencia de saturación analógica previa.

Códigos de salida: **0** análisis sin advertencias; **1** fallo técnico, dependencia ausente o archivo inválido; **2** advertencias de formato/sonoridad/picos o métricas no disponibles. Los errores de sintaxis de argumentos también devuelven 2 mediante argparse. En `export-wav`, código 2 puede acompañar un WAV correctamente creado: revisar el informe antes de repetir. `--json` escribe JSON en stdout; guardarlo localmente sin sobrescribir otro informe. Los fallos técnicos van a stderr.

### Diagnóstico manual de sincronía

```bash
studio sync '/ruta/video.mp4' '/ruta/mix_sync.wav' \
  --audio-marks 2 182 --video-marks 3 183.018 --uncertainty 0.01 --json
```

Marcar el mismo golpe inicial y final en ambos medios. Las marcas son segundos desde el origen de cada timeline, no PTS absolutos. El resultado informa offset `a0−v0`, deriva `Tv−Ta`, ppm, muestras a 48 kHz y fotogramas al FPS medio racional real. Transformación: `t_audio = a0 + (t_video−v0) × Ta/Tv`; factor de velocidad del video `Tv/Ta`. Offset positivo desplaza video más tarde; deriva positiva indica intervalo de video más largo. `--uncertainty` es una incertidumbre aportada por quien marca, no una estimación automática.

Se muestran start_time de los flujos para revisar sus orígenes, sin sumar offsets implícitos. Se rechazan intervalos inválidos y marcas fuera de duración. **Pendiente:** detección automática/correlación, extracción de referencia de cámara, inspección completa de PTS/VFR/discontinuidades y detección de deriva no lineal. Dos marcas no certifican sincronía ni CFR. No se corrige video ni se toca audio: verificar al inicio, medio y final, y visualmente con la púa. Si las marcas son ambiguas, repetir la selección manual o la prueba.

### Pruebas, límites y recuperación

**Resultado final: 17 pruebas pasadas**, incluidas exportaciones reales de Ardour. `git diff --check` y compilación Python sin errores. Los fallos iniciales del aislamiento y su repetición constan en los logs privados.

La regresión se ejecuta con `python3 -m unittest discover -s tests -v`. Requiere las utilidades y plugins locales; no usa Internet ni grabaciones del usuario. La ejecución inicial de Ardour dentro del aislamiento falló al crear sesiones. Fuera de ese aislamiento pasaron las pruebas con sesiones temporales independientes; no se ocultó el fallo como éxito.

Cobertura: rutas ALSA sin comandos PipeWire (incluidos errores/backend desconocido), conservación de preferencias sintéticas, calibración legacy explícita, básica y profesional, Unicode, importación a 5 s, no sobrescritura, plugins en bypass y parámetros guardados, exportación real mediante `ardour9-export` a PCM16/24, render sintético con limitador activado, análisis mono/estéreo 44,1/48 kHz PCM16/24/float, silencio, float sobre escala, dependencias/entradas inválidas, TPDF, offset/deriva de ambos signos y FPS 30000/1001. La exportación directa de Ardour prueba formato/rango; no certifica que esa utilidad aplique el perfil `.format` ni TPDF. La cuantización TPDF se ejerce por `export-wav`.

Pendiente con usuario: abrir la variante en GUI, comprobar conexión y señal físicas, ganancia EMG y Direct Monitor; toma de 10–15 min con XRUNs observados, ausencia de clipping y doble monitorización; comprobar compensación de plugins y transitorios; comparación A/B a igual volumen, bordones, rasgueo y aspereza, escucha mono/auriculares/teléfono; importar PCM24 (o PCM16) en Edits y comprobar marcas iniciales/finales. No se declara calibrado, sincronizado ni de grado profesional un resultado sin estas pruebas.

Recuperación: seguir usando `--profile basic` para proyectos nuevos. En la variante, dejar extras en bypass y EQ A activa restaura el punto de partida de mezcla. No ejecutar los Lua directamente sobre sesiones existentes. `finish` rechaza `session/` existente: ante fallo conservar carpeta parcial y logs, crear otro destino o mover manualmente la carpeta parcial a un respaldo tras cerrar Ardour; nunca borrarla si contiene tomas. Las modificaciones XML de sesiones nuevas tienen respaldos fechados. Los perfiles no alteraron preferencias globales; si se instalan manualmente, retirar solo los archivos añadidos con Ardour cerrado. Las exportaciones son archivos nuevos; conservar fuentes y WAV float. No hay `setup`, `backup` ni `restore` implementados y no se ofrece reversión automática de cambios manuales.

## Conservación de sesiones y proyectos recientes

La plantilla `integrated` es un punto de partida para **sesiones nuevas**. Una sesión mezclada puede tener niveles distintos tras analizar su propia toma; conservarlos, sin reaplicar la plantilla. Los ajustes y mediciones de sesiones personales se documentan en `private/CONTEXTO_ACTUAL.md`, excluido de Git. Consultar ese contexto antes de intervenir; no trasladar sus valores a todas las canciones.

Para varias tomas simultáneas, conservar la pareja de playlists de pastilla y micrófono de la misma interpretación. Al elegir una toma final, comprobar ambas selecciones; preservar las alternativas, posiciones y marcas. La presencia de ACE EQ o compresor no implica que procesen: comprobar bypass del inserto, Enable interno y automatización. No activar efectos solo porque estén disponibles ni compensar latencia acústica automáticamente.

Por petición del usuario, las sesiones de ensayo no deben quedar visibles en proyectos recientes. El 12 de diciembre de 2026 se retiraron únicamente las entradas identificadas como pruebas, con Ardour cerrado, respaldo y escritura atómica; no se borraron medios ni sesiones. Para futuros ensayos, usar configuración aislada si el mecanismo está comprobado; en caso contrario, registrar las entradas añadidas y retirar solo esas entradas al terminar, con Ardour cerrado. No vaciar la lista completa ni restaurar una lista antigua que borre proyectos recientes legítimos. Esta limpieza no está automatizada en la CLI ni en los tests.

Actualización documental del 12 de diciembre de 2026: no cambia código, plantillas, sesiones ni calibración. La última regresión completa sigue siendo la de 23 pruebas indicada arriba; no representa nuevas pruebas físicas ni una validación de la exportación del usuario.
