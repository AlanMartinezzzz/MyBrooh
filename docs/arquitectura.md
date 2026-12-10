# Arquitectura

## Resumen
Brooh es una aplicación de escritorio en **Python** con **PySide6** (Qt 6). El código está en `Brooh/`,
repartido en módulos por tema. `main.py` solo arranca Brooh (bienvenida, presentación y ventana). La IA vive
aparte, en `brooh_ia.py`, con dos ayudantes: `brooh_acciones.py` (acciones en tu PC) y `brooh_voz.py`
(voz y oído) (ver «Brooh IA»).

### Módulos
Están en **capas**: cada módulo importa a los de arriba con `from <módulo> import *` y nunca a uno de abajo,
así que no hay importaciones circulares.

| Módulo | Contenido |
|---|---|
| `comun.py` | Librerías de Python y Qt, `CARPETA` (imágenes) y `ARCHIVO_PRINCIPAL` (ruta de `main.py`) |
| `ajustes.py` | Sección 1: tamaños, tiempos, `VERSION`, archivos de datos, `FORMATOS`, `INVENTARIO` |
| `utilidades.py` | Secciones 2 y 5: `mezclar`, `limitar`, `suave`, posiciones (`rect_en_pantalla`, `BARRA`), `preparar_registro` |
| `temas.py` | `TEMAS`, estilos, `aplicar_tema`, `color_ventana`, `aplicar_calidez`, `registrar_tema`, `publicar_tema` |
| `sistema.py` | Ventanas en Mac y sección 4: iniciar con Windows (`winreg`) o Mac (LaunchAgent) |
| `config.py` | Sección 3: `cargar_config`, `guardar_config` (migra nombres viejos) |
| `herramientas_pdf.py` | Sección 6: `convertir_varios`, `dividir_pdf`, `rotar_pdf`, `pdf_a_imagenes`, `HiloTrabajo`... |
| `dibujos.py` | Sección 6b: `pintar_icono`, `pintar_ojos` (los usan Brooh y la ventanilla) |
| `sonidos.py` | `Sonidos`: los clics, hechos con matemáticas |
| `captura.py` | Captura inteligente: recorte de pantalla, OCR (`LectorTexto`, guarda cada línea con su caja en `lineas`) y `pintar_traduccion()` (pinta la traducción en el lugar de cada línea) |
| `traduccion.py` | Traducir una captura: el system prompt (`INSTRUCCIONES_TRADUCTOR`) y los arreglos de antes (`preparar_textos`) y después (`terminar_traducciones`). Funciones puras; las usa `TraductorImagen` |
| `enfoque.py` | Modo enfoque, distracciones, tareas y metas |
| `seguridad.py` | Ayudantes de seguridad: escapar AppleScript/PowerShell, enlaces seguros, huellas SHA-256 |
| `actualizaciones.py` | Aviso de versión nueva (consulta la lista oficial de GitHub; solo avisa) |
| `ayuda.py` | `Demo` (animaciones dibujadas), `GloboAyuda` (la demo del «?»; sale tras 500 ms con el mouse encima, `ms_sobre_ayuda`) y `Recorrido` (bienvenida) |
| `islas.py` | Sección 9: islas (música, clima, rendimiento, modo juego) e isla de estudio (Pomodoro) |
| `ventanas.py` | `VentanaPintada` (base de vidrio), `VentanaManual`, `VentanaAjustes`, `reiniciar_brooh` |
| `bienvenida.py` | `VentanaPoliticas` (bienvenida por pasos) e `IntroBrooh` (presentación) |
| `ventanilla.py` | Sección 8: clase `Ventanilla`, el 3er modo de Brooh (opciones + vista previa) |
| `ventana_brooh.py` | Sección 7: clase `Brooh`, en sub-secciones 7.1 a 7.14 |
| `main.py` | Índice, lista de módulos y arranque (`if __name__ == "__main__"`) |

**Colores del tema entre módulos.** Cada módulo tiene sus propias variables globales, y `from temas import *`
copia los colores una sola vez. Por eso cada módulo llama a `registrar_tema(globals())`, y `aplicar_tema` /
`aplicar_calidez` escriben los colores nuevos (`COLOR_*`, `ESTILO_ACTUAL`, `TEMA_ACTUAL`...) con
`publicar_tema(nombre, valor)` en todos los módulos registrados.

**Nombres con `_`.** `import *` no copia los nombres que empiezan con `_` (por ejemplo `_HILOS_VIVOS`); los
módulos que los usan los importan por nombre: `from herramientas_pdf import _HILOS_VIVOS`.

```
QApplication
└── Brooh (QWidget)               ventana sin bordes, transparente, siempre encima
    ├── QTimer (cada 12 ms)        → paso_de_animacion()   actualiza estado y animaciones
    │                              → paintEvent()          dibuja todo con QPainter
    ├── QSystemTrayIcon            ícono y menú en la bandeja
    ├── HiloTrabajo (QThread)      trabajos de PDF en segundo plano
    └── Ventanilla (QWidget)       3er modo: ventana normal (su propio QTimer e HiloTrabajo)
```

## Bucle de animación
La ventana real tiene **tamaño fijo** (`WIN_W × WIN_H`). Lo que crece es la isla que se dibuja adentro.
Así la animación es fluida y no depende del sistema de ventanas.

En cada `paso_de_animacion()`:
1. Revisa si el mouse está sobre la isla y decide si debe estar abierta.
2. Mueve `self.apertura` (0 = dormido, 1 = despierto) con un resorte: `velocidad_apertura`, atracción `0.32`, freno `0.68`.
3. Actualiza la **máscara** (`setMask`) para que los clics fuera de la isla pasen a las ventanas de abajo.
4. Avanza el inventario (`inv_ms`), el brillo y las sacudidas de las casillas, y el parpadeo del mando.
5. Pide redibujar con `update()`; dormido y quieto redibuja menos para ahorrar batería.

## Brooh dormido
Cuando `self.apertura` es casi 0, `paintEvent` llama a `pintar_dormido()`:
- `dormido_base.png`: trapecio + sombra + Brooh en relieve. Las sombras neumórficas ya vienen
  dibujadas en la imagen (se generan con `diseño/generar_dormido.py`), porque calcular desenfoques
  en cada cuadro sería lento.
- `dormido_ojos.png`: ojos cerrados con brillo; su opacidad sube y baja con `sin(t)` para que "respiren".
- Las "z" se dibujan con texto.
La variable `sueño = 1 - limitar(apertura * 3)` hace la transición: el trapecio se desvanece y la isla aparece.

## Brooh despierto (la pantalla)
- `despierto_base.png` (pre-generado): la pantalla de vidrio con su sombra, borde y reflejo.
- `pintar_barra()` dibuja la barra (`BARRA`: zona, ícono, x, nombre) y `pintar_pantalla()` el contenido.
- `rect_en_pantalla(x0, y0, x1, y1)` ubica rectángulos dentro de la pantalla (x = 0 es su borde izquierdo).
- Al despertar, `paintEvent` escala todo desde arriba al centro (`escala_despierto()`).
- La máscara usa `despierto_silueta.png`: los clics fuera de la pantalla pasan a las ventanas de abajo.

## Pantallas (`self.pantalla`)
| Valor | Qué muestra | Se llega desde |
|---|---|---|
| `inicio` | Los ojos grandes | Al despertar, o con ✕ |
| `pdf` | Convertir a PDF | Botón 📄, o soltando archivos |
| `opciones` | Interruptores y Vista | Botón ⚙ |
| `pronto` | Herramienta "Próximamente" | Botones bloqueados |
| `aviso` | Mensaje corto | Vista: Centrar o Tema |

**Clics:** `zonas()` devuelve `{nombre: rectángulo}` de lo que se ve; `zona_en()` busca cuál tocó el mouse
y `accion(zona)` hace lo que corresponde. En **modo depuración** todas las zonas se dibujan con su nombre.

## Estados del trabajo (`self.estado_pdf`)
```
reposo ──acción──▶ trabajando ──éxito──▶ listo
   ▲                       │
   └──Quitar / Otro──── error ◀──falla──┘
```

## Conversión a PDF
1. **Imágenes**: `imagen_a_pdf()` las dibuja con `QPdfWriter` (no necesita nada instalado).
2. **Documentos**: LibreOffice si está instalado (perfil temporal propio).
3. Si no, **Microsoft Office** por PowerShell (`SCRIPTS_OFFICE`: Word, PowerPoint, Excel), en solo lectura y sin avisos.
4. **Unir**: cada archivo se convierte en una carpeta temporal y `unir_pdfs()` los junta con `pypdf`.
5. Todo programa externo pasa por `ejecutar_programa()` con límite de `SEGUNDOS_MAXIMOS`.
6. **Un PDF** (`pypdf`): `dividir_pdf`, `rotar_pdf`, `cambiar_contrasena`; `pdf_a_imagenes` usa `QPdfDocument` (QtPdf).
7. Todo trabajo largo corre en `HiloTrabajo(funcion, *argumentos)`: la función recibe `avanzar=` y devuelve
   `(creados, errores)`. Señales: `avanzo(texto, número, total)` y `termino(creados, errores)`.
8. **Brooh adivina**: `modo_pdf()` decide qué mostrar: `vacio`, `un_pdf`, `unir_pdfs` o `convertir`.

## Los 3 modos de Brooh
| Modo | Qué es | Dónde |
|---|---|---|
| Dormido | Trapecio pegado arriba | `Brooh` (apertura ≈ 0) |
| Despierto | Pantalla de vidrio con barra de botones | `Brooh` (apertura ≈ 1) |
| Ventanilla | Ventana normal para trabajar con archivos | `Ventanilla` (sección 8) |

## La ventanilla (`Ventanilla`, sección 8)
- `Brooh.agregar_archivos()` la crea con `rect_visible()` (de dónde sale) y se esconde; `al_cerrar_ventanilla()` lo regresa.
- Animación: `crece` va de 0 a 1; la tarjeta se dibuja entre la pantallita de Brooh y su tamaño completo,
  y los ojos viajan del centro al encabezado. Al cerrar, `crece` vuelve a 0 y entonces se cierra de verdad.
- `modo_de_archivos()`: `vacio`, `un_pdf`, `unir_pdfs` o `convertir`. Pasos (`self.paso`): `editar` → `trabajando` → `listo`/`error`.
- **`elementos()`**: la columna izquierda como lista `(tipo, zona, rect, datos)`. La misma lista sirve para
  dibujar (`pintar_izquierda`) y para los clics (`zonas`), así nunca se desalinean.
- Vista: `cuadricula()`/`centros()` acomodan las páginas al tamaño (se puede estirar); si no caben, rueda del mouse.
  Miniaturas con `QPdfDocument.render()`, máximo 2 nuevas por paso para que no se trabe.
- Ventana sin bordes pero completa: `startSystemMove()` / `startSystemResize()` (las hace Windows),
  maximizar propio (`alternar_maximizar` usa el área de trabajo del monitor), `showMinimized()`.
- Girar: `angulos` = {página: grados}; cada página tiene su resorte (`angulos_mostrados`, `velocidades`).
  `rotar_pdf()` acepta un número (todas) o ese diccionario (solo esas).
- Trabajando: `que_se_trabaja()` dice qué páginas marcar; `avanzar_vista()` las marca una por una
  (`SEGUNDOS_POR_PAGINA`, máximo `SEGUNDOS_MAXIMOS_VISTA`). Si el hilo termina antes, espera a que la vista llegue al final.
- Miniaturas con calidad 300/600/900 px según qué tan grandes se ven (maximizada = más detalle).
- Elegir páginas: `marcadas = {accion: set()}` (separar, quitar, girar); Shift+clic con `ultima_tocada`.
- Ordenar: `orden` (lista); al arrastrar, `orden_en_vista()` ya muestra la página en su nuevo lugar y las demás
  se deslizan (`posiciones`).
- `nombre_de_zona()`: el nombre que aparece al dejar el mouse encima. `changeEvent()`: al minimizar, Brooh reaparece.
- Contraseña: `QLineEdit` reales; `colocar_campos()` los pone donde dice `elementos()` y les da el color del tema.

## Conversión rápida (`convertir_varios`, sección 6)
- Imágenes con `QPdfWriter`; documentos **por lotes**: `convertir_con_office()` abre Word/PowerPoint/Excel UNA vez
  (script `PLANTILLA_LOTE_OFFICE` que recibe la lista en `BROOH_LISTA` y escribe `OK<tab>n` por archivo) y
  `convertir_con_libreoffice()` manda todos los archivos en una sola llamada de LibreOffice.
- `ejecutar_leyendo()` lee lo que escribe el programa renglón por renglón (para el progreso) con un reloj
  (`threading.Timer`) que lo detiene si tarda demasiado.
- Office primero si está instalado (`office_instalado()` revisa el registro de Windows); si no, LibreOffice.

## Vista previa de documentos (secciones 6 y 8)
- `preparar_vistas()` corre en un `HiloTrabajo` y convierte los Word/Excel/PowerPoint a `CARPETA_VISTAS` (temporal).
  El resultado se guarda en `_VISTAS_PREVIAS[(ruta, fecha)]` (si cambias el archivo, se prepara otra vez).
- La ventanilla los ve con `documento_vista()` / `miniatura_archivo()`; `lo_que_se_ve()` muestra todas las
  páginas si es un solo documento.
- Al convertir, `convertir_varios(..., ya_convertidos=...)` solo copia lo que ya estaba listo.
- Los hilos de vista previa se guardan en `_HILOS_VIVOS` para que no se borren si cierras la ventanilla.

## Isla de estudio (sección 9)
- `IslaPomodoro(QWidget)`: ventana pegada arriba (como Brooh). Brooh la abre con `abrir_isla()` y se esconde;
  `al_cerrar_isla()` lo regresa. Tamaños: `ISLA_ELEGIR`, `ISLA_ANCHO[diseño]` × `ISLA_ALTO`, `ISLA_PERSIANA`;
  `ancho_visto`/`alto_visto` se acercan suave al tamaño meta y la máscara (`setMask`) sigue a la forma.
- Pomodoro: `paso` (`elegir`/`corriendo`), `fase` (`enfoque`/`descanso`/`largo`), `fin` con `time.monotonic()`,
  `pausa` guarda lo que faltaba. `siguiente_fase()` → `avisar()` (sonido, bandeja, se abre y luego se re-enrolla).
- Música: `LectorMusica(QThread)` corre un bucle `asyncio` que pregunta al control de medios de Windows
  (`GlobalSystemMediaTransportControlsSessionManager`) cada segundo y manda un `dict` con la señal `cambio`.
  Las órdenes ⏮ ⏯ ⏭ van por una `queue.Queue`. `posicion_musica()` calcula el avance entre lecturas.
- Ajustes guardados en `QSettings("Brooh", "Pomodoro")`: ritmo, minutos a tu gusto y diseño.

## Firmar (secciones 6 y 8)
- `firmar_pdf(ruta, png, pagina, (x, y, ancho, alto), carpeta)`: dibuja la firma en una hoja transparente del
  mismo tamaño (`QPdfWriter` a 72 ppp = puntos del PDF) y la junta con la página (`merge_transformed_page`).
- `quitar_fondo_blanco(imagen)`: lo blanco se vuelve transparente y recorta lo que sobra (firmas pegadas).
- Ventanilla: `firma_imagen()` arma la firma según el modo (trazos, texto con letra de firma o imagen);
  `firma_lugar` = (página, rectángulo de 0 a 1); `lugar_firma()` ajusta el alto a la forma de la firma.
  Zonas `firma_pad`, `firma_objeto` y `firma_esquina` se manejan en los eventos del mouse.
- Lectura hoja por hoja: `elegir_vista_inicial()`, `pagina_actual()` e `ir_a_pagina()`.

## Zoom: visor de hojas y de lectura (sección 8)
- `vista` = `"hojas"` o `"lectura"`; `zooms = {vista: zoom}` (guardados en `QSettings("Brooh", "Ventanilla")`).
  `ZOOM_TODA` (= 0) significa "Hoja completa". `zoom_real()` lo pasa a número y `zoom_visto` se acerca suave.
- `lugares(area, cantidad, fuente)` devuelve el **rectángulo real** de cada hoja (con `proporcion()` = alto/ancho):
  hojas → cuadrícula de `ANCHO_HOJA_100 × zoom`; lectura → una columna del ancho de la vista × zoom.
- `cambiar_zoom(nuevo, ancla, vista)` guarda qué hoja y qué punto están bajo el mouse (`ancla_zoom`);
  `seguir_ancla()` mueve la vista en cada cuadro para que ese punto no se escape.
- `pintar_hoja(..., rect=)` dibuja la hoja justo en su rectángulo (si está girada, se encoge para caber).
- `puede_dibujar()` dibuja páginas nuevas solo durante `MS_DIBUJO_POR_PASO` ms por cuadro.

## Herramientas nuevas (sección 6)
- `quitar_paginas(ruta, {indices})`, `ordenar_paginas(ruta, [orden])`, `aligerar_pdf(ruta, nivel)` (`NIVELES_LIGERO`:
  calidad JPG y tamaño máximo de las fotos; usa Pillow). Si el PDF no se puede aligerar, no deja archivo nuevo.
- `texto_de_paginas({0, 1, 2, 4})` → `"1-3, 5"`; `tamano_legible(bytes)` → `"2.3 MB"`.

## Cara de Brooh (sección 6b)
- `pintar_ojos(..., expresion=)`: `EXPRESIONES` cambia el alto de cada ojo, la apertura y la mirada.
  - Cada ojo es `forma_mochi(rect)`: un «squircle» (superelipse) un poco más ancho abajo.
  - Al cerrarse, el ojo baja y se ensancha (squash).
- `curva_parpadeo(avance)`: la apertura durante un parpadeo (cierra, pausa y abre con rebote).
  - `Brooh.apertura_ojos()` la usa con los cuadros de `APERTURA_OJOS_AL_PARPADEAR` solo como reloj
    (`MS_POR_CUADRO_PARPADEO`); a veces encadena un doble parpadeo (`doble_parpadeo`).
  - `parpadeo_ciclico(tiempo, periodo)` hace lo mismo para la ventanilla y las islas.
- `Brooh.animar_mirada()` (en cada paso): la mirada (`mirada_x`, `mirada_y`) persigue al mouse con `resorte()`.
  Con el mouse quieto más de 2.5 s, `vistazo` agrega miraditas a los lados. `mirada()` solo lee ese valor.
- `pintar_vidrio()`: grano (`textura_grano()`, se hace una vez), viñeta, reflejo y luz que respira; lo usan Brooh y la ventanilla.

## Traducir en la captura (`captura.py` + `TraductorImagen`)
1. `preparar_para_leer()` guarda el recorte listo para el lector (con Pillow): en grises, con
   `autocontrast` y, si la letra es chica, agrandado con Lanczos hasta que un renglón mida `ALTO_PARA_LEER`
   (36 px; entre ×1 y ×4, con el lado más largo hasta `LADO_MAXIMO_LECTURA`). `_alto_de_renglon()` mide el
   renglón típico con las filas que tienen tinta. Devuelve la escala, que se guarda en `escala_lectura`.
   - No se usa umbral (blanco y negro puro) ni enfoque: en las pruebas empeoraban la lectura.
   `LectorTexto` lee esa imagen y guarda cada línea con su caja:
   - en Windows, la caja que abarca las `words[].bounding_rect`;
   - en Mac, `boundingBox()` (va de 0 a 1 y cuenta desde abajo).
2. `RecorteDePantalla.traducir_en_imagen()` pasa las cajas a píxeles del recorte (entre `escala_lectura`) y
   las junta con `agrupar_parrafos()`.
   - Primero `unir_trozos()` pega los trozos de un mismo renglón: el lector a veces lo parte en dos (por unas
     comillas o un espacio grande). `_mismo_renglon()`: se enciman más de la mitad a lo alto y el hueco entre
     ellos es menor a 1.5 renglones (dos columnas de verdad quedan más separadas).
   - Ordena por posición vertical. Un renglón continúa un `Parrafo` si está pegado abajo (separación menor a
     0.6 renglones), tiene altura parecida (±30 %) y está alineado a la izquierda o al centro.
   - Un renglón que empieza con viñeta o número (`MARCA_DE_LISTA`) siempre abre párrafo nuevo.
   - `Parrafo.texto` une los renglones, y una palabra cortada con guion se vuelve a pegar.
   Luego carga Brooh IA sin abrir su ventana (`Brooh.cargar_ia()`) y lanza `TraductorImagen` con
   `nucleo.lanzar()`, con un texto por párrafo.
3. `TraductorImagen` pide en partes de hasta 12 textos o 1600 letras (`partes()`) y avisa con `avance`.
   - Si una parte regresa con otra cantidad de traducciones, `traducir_parte()` la parte en dos y vuelve a pedir.
   - Si Ollama está cerrado, `elegir()` lo abre y espera hasta 20 s.
   - Traduce con `TEMPERATURA_TRADUCCION` (0.1; el chat usa 0.5): `HiloRespuesta.temperatura` cambia solo la
     de ese hilo (`opciones()`). Así la misma captura sale igual cada vez.
   - Las reglas y los arreglos están en **`traduccion.py`** (funciones puras, sin ventanas ni hilos):
     `textos → preparar_textos() → cerebro → leer_traducciones() → terminar_traducciones()`.

### `traduccion.py`
- **`INSTRUCCIONES_TRADUCTOR`** (el system prompt), por secciones: idioma, errores del lector, terminología
  técnica, naturalidad, concordancia, revisión antes de responder y salida (solo una lista JSON). Termina con un
  ejemplo de entrada y salida. Arma la terminología con `VOCABULARIO_TECNICO` y los giros con
  `FRASES_NATURALES`, así que para agregar un término basta una línea en esas tablas.
- **`idioma_destino()`** decide el idioma de toda la captura (palabras comunes y acentos): si casi todo está en
  español, al inglés; si no, al español. Se le dice al cerebro en el mensaje.
- **Antes de traducir**, `preparar_textos()` arregla lo que el lector leyó mal y se puede deducir sin dudas:
  - `reparar_caracteres()`: caracteres estrechos (`PARECIDOS`: 1, l, I). Si el texto habla de caracteres,
    letras o trazos (`HABLA_DE_CARACTERES`), los repetidos de una lista entre comillas (`LISTA_DE_CARACTERES`)
    se vuelven distintos. Si la lista tiene coma antes de «or» («"1", or "1"»), eran tres y agrega el que falta.
  - `reparar_codigos()`: un código HTTP que no existe («HTTP 563») se cambia por el único real que sale
    cambiando un dígito parecido (`DIGITOS_PARECIDOS`: 6↔0, 8↔3…). Si hay dos posibles, no lo toca.
- **Después de traducir**, `terminar_traducciones()`:
  - `limpiar_salida()` quita «Traducción:», notas al final o comillas que envuelven todo;
  - `copiar_caracteres()` regresa los caracteres entre comillas del original si el cerebro los cambió;
  - al español, `pulir_espanol()` aplica `CORRECCIONES` (si el original dice X y el cerebro escribió Y, se cambia
    por Z: «pinchazos de rendimiento» → «cuellos de botella», «los métricos» → «las métricas», «servicios
    downstream» → «servicios posteriores»…) y pasa a singular lo que va con 1 («1 reintentos» → «1 reintento»,
    solo si el original decía «1 retry»; `_singular()` no toca palabras dudosas como «mes» o «análisis»);
  - `abrir_signos()` agrega «¿» y «¡» donde falten.
- **Regla de diseño:** las instrucciones guían el estilo; lo que tiene que salir bien siempre va en código, porque
  el cerebro de la PC (7B) no cumple todas las reglas aunque estén escritas.

4. `al_traducir()` llama a `pintar_traduccion(imagen, [(Parrafo, traducción)])`. Por párrafo, `_acomodar()`:
   - Pinta en píxeles reales: le quita a la imagen su `devicePixelRatio` (125 %, 150 %…) y se lo regresa al
     final. Si no, QPainter multiplicaría letra y posiciones por esa escala.
   - Usa una sola caja `FONDO_TRADUCCION` (blanco) para todo el párrafo, escrita en `LETRA_TRADUCCION` (negro).
   - Elige una sola letra (`_letra_del_parrafo()`): el tamaño del renglón del medio y el grosor de la mayoría.
     - Por renglón, `_medir_letra()` usa `FUENTE_SISTEMA` (no la del estilo de Brooh). El tamaño sale sobre todo
       del ancho del original (`tightBoundingRect`), con el alto como límite: nunca más grande, salvo un 30 % si
       el texto leído tiene letras que cuelgan (el lector lee «9» como «g»).
     - Es negrita si el original tiene 30 % más tinta (`_Lienzo.tinta()`).
   - **Varios renglones:** `_renglones()` parte la traducción al ancho del párrafo, con el mismo espacio entre
     renglones que el original. Si salen más renglones de los que caben, el párrafo entero se achica (`ACHIQUES`,
     hasta 60 %) y solo al final la caja crece hacia abajo. Si el original estaba centrado, cada renglón va
     centrado.
   - `_acomodar()` devuelve un `Acomodo` (caja blanca, radio, fuente, renglones, tamaño y achique). Después,
     `_igualar_parrafos()` deja del mismo tamaño los párrafos de varios renglones que en el original tenían la
     misma letra (±12 %): todos toman el achique del que más se achicó (`tope`).
   - **Un renglón suelto** (título, botón): no se parte. Crece hacia el fondo libre (`_espacio_de_un_renglon()`):
     a los dos lados si estaba centrado (como en un botón), si no a la derecha. Si no cabe, se achica hasta 75 %
     y luego se aprieta a lo ancho (`QPainter.scale`).
5. Paso `traducida`: `acciones` cambia a Copiar imagen / Guardar / Ver original / Explicar en el chat.
   - Con `fallo`, `avisar_y_volver()` muestra qué falta y regresa la barrita. `mandar_al_chat()` solo corre con
     «Explicar en el chat».

## Temas y estilos (`temas.py`)
- `TEMAS` tiene dos paletas base, `claro` y `oscuro`, con los mismos nombres (`luz`, `texto`, `boton`...).
- **Estilos** (`ESTILOS`): `estandar`, `relieve`, `analogico`, `abismo`, `ruinas`. `config["estilo"]` guarda el
  estilo y `config["tema"]` se deduce de él (todos los estilos son oscuros). Desde Beta v3 Relieve es solo negro:
  `config["tono"]` se sigue guardando por compatibilidad, pero ya no cambia nada.
- **Variantes** (`VARIANTES`): un tema completo por estilo (`estandar`, `relieve`, `analogico`, `abismo`,
  `ruinas`). Cada una guarda:
  - `colores`: los que cambian sobre `TEMAS[claro|oscuro]`;
  - `ventanas` y `texto`: el fondo y el texto de Ajustes, el Manual y la bienvenida;
  - `papel`: las hojas del Manual;
  - `cuerpo`: el cuerpo de Brooh en Brooh IA;
  - `ambiente`: `None`, `"motas"` o `"luciernagas"`;
  - `sufijo`: el de sus imágenes y su ícono;
  - `material`: `vidrio` (Estándar), `relieve`, `camara`, `abismo` o `piedra` (ver `materiales.py`);
  - `letras`: la familia de cada papel (`texto`, `titulo`, `numero`, `etiqueta`, `frase`) y `mayusculas`,
    `espacio`, `escala`, `escala_titulo` y `cursiva`.
- **Letras:** `cargar_fuentes()` (la llama `main.py` después de crear la `QApplication`) carga los `.ttf` de
  `fuentes/` con `QFontDatabase.addApplicationFont`. `fuente(papel, puntos, peso)` da la `QFont` del estilo
  (mayúsculas y espaciado en títulos y etiquetas, números del mismo alto con `lnum`/`tnum`). Si una familia no
  cargó, usa la del sistema. `aplicar_tema` publica `MATERIAL_ACTUAL`, `LETRAS`, `FUENTE_UI` (la de texto),
  `FUENTE_TITULO`, `FUENTE_NUMERO`, `FUENTE_ETIQUETA` y `FUENTE_FRASE`.
- Funciones:
  - `estilo_valido()` pasa los estilos viejos a los nuevos (`ESTILOS_VIEJOS`: Formal → Relieve, Pastel → Estándar);
  - `tema_de()` y `variante_de()` deciden el tema y la variante;
  - `aplicar_tema(estilo=..., tono=...)` llena `COLOR_LUZ`, `COLOR_TEXTO`... y publica `ESTILO_ACTUAL`,
    `TONO_ACTUAL`, `TEMA_ACTUAL` y `VARIANTE_ACTUAL` en todos los módulos registrados;
  - `datos_variante()` devuelve los datos de la variante actual;
  - `color_ventana()` y `fondo_ventanas()` colorean las ventanas;
  - `ruta_icono("png"|"ico")` e `icono_del_estilo()` dan el ícono del estilo.
- `Brooh.usar_tema()` aplica el estilo de la config. `imagenes_del_estilo()` carga (una vez) las imágenes de
  la variante: `frames/dormido_base{sufijo}.png`, `dormido_ojos{sufijo}.png` y `despierto_base{sufijo}.png`.
  Si falta alguna, usa la de Estándar.
- `pintar_ambiente()` (`dibujos.py`) dibuja las motas de Abismo o las luciérnagas de Ruinas:
  - lo llaman `pintar_vidrio()` (Brooh despierto, ventanilla, isla de enfoque) y `VentanaPintada.paintEvent()`;
  - cada partícula sale de `_azar_fijo(i)` y del tiempo, sin guardar listas.
- **Cambiar de estilo reinicia Brooh.** `aplicar_ajuste("estilo" | "tono")` guarda y llama a
  `cambiar_estilo_reiniciando()`:
  0. si `ocupado_para_reiniciar()` devuelve algo (sesión de enfoque viva, pantalla `enfoque_fin` o `respirar`, o
     `Ventanilla.trabajando()`), solo avisa con `decir()` y crea `reloj_estilo_pendiente` (QTimer de 2 s) que vuelve a
     llamar a la función hasta que esté libre; si el estilo guardado ya es `VARIANTE_ACTUAL`, cancela la espera;
  1. avisa al usuario;
  2. llama a `actualizar_iconos_de_accesos()`;
  3. a los 900 ms, `reiniciar_brooh([ARGUMENTO_APARIENCIA])`.

  Con `--abrir-apariencia`, `main.py` no muestra la intro y abre `abrir_apariencia()`. `reiniciar_brooh()` no
  pasa al proceso nuevo `--abrir-apariencia` ni `--al-iniciar-windows`.
- **Íconos:**
  - `main.py` llama a `QApplication.setWindowIcon(icono_del_estilo())`; la bandeja y la ventanilla lo usan también.
  - En Windows, con el `.exe`, `actualizar_iconos_de_accesos()` (`sistema.py`):
    1. copia `frames/iconos/brooh{sufijo}.ico` a `~/.brooh/iconos/`;
    2. cambia `IconLocation` de los `Brooh.lnk` del Escritorio y de Inicio que apuntan a este `Brooh.exe`.

    Usa PowerShell en segundo plano y pasa las rutas en variables de entorno. Corre al arrancar, porque
    `actualizarBrooh.bat` recrea los accesos con el ícono del `.exe`, y al elegir el estilo.
- `config.py` (versión 5) migra `estilo: formal` → `relieve` y `pastel` → `estandar`.

## Materiales (`materiales.py`)
Pinta las piezas con el material del estilo. Cada función devuelve `None` o `False` en Estándar (`vidrio`), y
quien la llama dibuja lo de siempre; así Estándar no cambia.
- `pintar_superficie(pintor, rect, radio, tipo, arriba_recto)`: el cuerpo de una ventana, isla, tarjeta o barra
  (relieve con sombras, cámara con tornillos y filete de latón, abismo con filo de plata y adornos en las esquinas,
  piedra con grano, remaches, filo de oro y musgo). Devuelve la forma.
- `pintar_capa_pantalla(...)`: el acabado de la pantalla de Brooh, la ventanilla y la isla de enfoque (en lugar de
  `pintar_vidrio`).
- `pintar_boton_material(...)`: botones normales, principales y redondos (en Abismo, rombos); devuelve el color
  del texto.
- `pintar_interruptor_material`, `pintar_pozo` + `pintar_opcion_elegida` (selector de segmentos),
  `pintar_eleccion_menu`, `pintar_fila_material` y `pintar_separador_material`.
- Tablas: `RADIO_VENTANA`, `RADIO_ISLA` y `RADIO_BOTON_MATERIAL` (qué tan redondas son las esquinas).
- Brooh IA: `colores_ia()` le pasa `material` y `letras`; `_hoja_del_material()` (`brooh_ia.py`) ajusta las
  esquinas, el botón principal (latón, oro, plata o blanco) y las letras de títulos y números.

## Depuración
- `probar.bat` define `BROOH_DEPURAR=1` → `MODO_DEPURACION = True`.
- `registro` (módulo `logging`): `registro.info(...)`, `registro.debug(...)`, `registro.exception(...)`.
  Se guarda en `~/.brooh/brooh.log` (máx. 500 KB, 2 copias). En depuración también sale en la consola.
- `sys.excepthook`: cualquier error no atrapado queda en el registro.
- `pintar_depuracion()` (solo con `BROOH_ZONAS=1`): zonas clicables y estado sobre la pantalla.

## Islas (secciones 7 y 9)
- La ventana de Brooh mide `VENTANA_ANCHO` = 1000; Brooh se dibuja en sus `LIENZO_ANCHO` = 400 del centro
  (`LIENZO_X`). Los lados son transparentes y la máscara deja pasar los clics: ahí viven las islas.
- Cada isla tiene: visibilidad (`mini`, `vis_hoy`, `vis_rend`, 0→1), extensión (`extension`, `ext_hoy`, `ext_rend`,
  compacta 0 → extendida 1, resorte suave en `paso_de_animacion`), un rectángulo que se interpola entre los dos tamaños
  (`rect_isla_dormido`, `rect_isla_hoy`, `rect_isla_rend`) y sus zonas de clic (`zonas_isla_*`). Solo una se extiende a la vez
  y se encoge sola a los 2.5 s sin mouse. `actualizar_mascara()` une el mando + las islas visibles.
- `pintar_fondo_isla()` dibuja el material común (mismo que el mando). Los contenidos compacto y extendido se cruzan
  con opacidad durante la animación.
- **Música:** `LectorMusica` filtra por app (`APPS_DE_MUSICA`, `es_app_de_musica`); `VolumenMusica` usa pycaw
  (volumen y medidor de sonido por app) para el volumen y el ritmo (`actualizar_golpe`). `color_de_portada()` elige el color.
- **Hoy:** `LectorClima(QThread)` → Open-Meteo (geocoding + forecast) cada `CLIMA_CADA_MINUTOS`; `tipo_de_clima()` traduce
  el código WMO; `pintar_clima()` dibuja los iconos.
- **Rendimiento:** `LectorRendimiento(QThread)`: psutil (CPU, RAM, disco, red) y contadores PDH de Windows para la GPU
  (`\GPU Engine(*)\Utilization Percentage`, motores 3D). `pintar_icono_hw()` dibuja los iconos.
- **Modo juego:** `LectorFPS(QThread)` detecta un juego en pantalla completa (`juego_en_pantalla()`), corre PresentMon
  (`--output_stdout`) solo mientras hay juego y calcula FPS con `MsBetweenPresents`. `BarraJuego(QWidget)` es una ventana
  aparte, siempre encima y transparente a los clics. `DescargaPresentMon`, `tengo_permiso_fps()`, `pedir_permiso_fps()`
  (grupo S-1-5-32-559) resuelven lo necesario.
- **Botones rápidos:** `RAPIDOS`, `zonas_rapidos()`, `pintar_rapidos()` (salen con `rapidos` 0→1 al acercar el mouse).
  Enrollado: `config["enrollado"]` + `enrollado_k` (todo lo dormido se escala hacia arriba) y `pintar_ceja()` con los ojos;
  la máscara queda en `rect_ceja()`. `islas_guardadas` fuerza las rayitas; `no_molestar` = despertar con clic + sin avisos.
- **Música:** `LectorMusica.ordenes` acepta `("posicion", segundos)` → `try_change_playback_position_async` (ticks de 100 ns).
  `abrir_app_de_musica()`: `spotify:` / `shell:AppsFolder\\<AUMID>` / traer su ventana al frente. Zonas `mus_progreso`, `mus_app*`.
- **Isla de estudio:** `esconder_para_brooh()` oculta la isla (sigue el reloj); `reaparecer()` solo se detiene si la isla se ve.
- **Resortes:** `resorte(valor, velocidad, meta)` (sección 2) da el rebote de `enrollado_k` y `guardado`; las islas guardadas
  se escalan en vertical desde arriba (`plegado(orden)`, `enrollar_isla()`), en cascada, en vez de encogerse de lado.
- **Islas discretas:** `ventana_ocupa_zona(zona_islas)` (cada ~0.5 s, borde real con DWM) → `islas_guardadas()` según
  `islas_arriba` (`discretas` / `siempre` / `escondidas`); en discretas el mouse en la orilla de arriba las revela
  (`revelar_hasta`). Guardadas = visibilidad 0 + `rayitas` 0→1 (`rects_rayitas`, `pintar_rayitas`), que entran en la máscara.
- **Pantalla completa:** `ventana_en_pantalla_completa()` (cada ~0.5 s) → `oculto` 0→1 con `setWindowOpacity`; la máscara
  queda en 1 px y no se dibuja. `saliendo` (primera conexión a `aboutToQuit`) evita encender lectores al cerrar.
- Configuración: `musica`, `estilo_musica`, `hoy`, `ciudad_clima`, `rendimiento`, `modo_juego`; `version_config` permite
  migrar configuraciones viejas en `cargar_config()`.

## Tareas y entregas (secciones 7 y 9)
- Datos: `cargar_tareas()` / `guardar_tareas()` → `~/.brooh/tareas.json` (lista de `{id, texto, fecha, hecha, creada, minutos}`);
  se guarda en un `.tmp` y se renombra para no dejarlo a medias. `dias_para()`, `texto_entrega()`, `orden_tareas()`.
- Pantalla `tareas`: `zonas_tareas()`, `pintar_pantalla_tareas()`, `accion_tarea()`; escribir con `CampoTarea(QLineEdit)`
  (Esc = cancelar) dentro de Brooh; `modo_tarea == "nueva"` mantiene a Brooh despierto. Otra fecha: `elegir_fecha()` (QCalendarWidget).
- Conexiones: expresión `preocupado` y `ms_feliz`; `pintar_aviso_entregas()` (dormido); puntitos en la isla Hoy;
  `IslaPomodoro.tarea_id` → `sumar_minutos_tarea()` al terminar un enfoque; `avisar_entregas_del_dia()` (config `aviso_tareas`).

## Captura inteligente (secciones 7 y 9)
- `iniciar_recorte()` esconde a Brooh y `tomar_foto()` (`screen.grabWindow(0)`) abre `RecorteDePantalla(QWidget)`:
  selección, barra de acciones y mensajes. `LectorTexto(QThread)` usa `Windows.Media.Ocr` (`modulos_ocr()`, winrt) sobre
  un PNG (se agranda ×2 si es chico). Portapapeles con memoria: `QClipboard.dataChanged` → `al_copiar()` → `self.copiados`.

## Brooh IA (`brooh_ia.py`)
`ventana_brooh.py` solo usa una clase: `BroohIA(colores, fuente, al_cambiar_atajo, preparar_ventana, herramientas)`.
- `Brooh.abrir_ia(texto=None, escuchar=False)` la crea la primera vez y llama a `abrir()`. Si la IA no está
  activada, abre el asistente; si lo está, muestra u oculta el chat (con `escuchar=True` empieza a escuchar).
- `preparar_atajo_ia(encender)` registra los dos atajos (escribir y hablar) solo si `ia_activada()` es
  verdadero, y `BroohIA` la vuelve a llamar cuando activas o desactivas la IA. Al desactivarla, el chat se
  esconde y deja de escuchar o hablar.
- `Brooh.herramienta_desde_ia(datos)` recibe las acciones que usan herramientas de Brooh (`enfoque`,
  `captura`, `pdf`).
- `colores_ia()` le pasa los colores del estilo actual, incluidos `ojo`, `brillo_ojos` y `cuerpo` para dibujar
  a Brooh.
- Al salir (`aboutToQuit`), `BroohIA.cerrar()` espera a los hilos o los detiene.

El archivo tiene 13 partes:

| Parte | Qué hay |
|---|---|
| 1. Datos y ajustes | `~/.brooh/ia/ajustes.json`: `activada` (`None` = aún no se preguntó), `modo` (`auto`/`local`/`nube`), `modelo_local`, `modelo_nube`, `clave_guardada`, `preguntar_nube`, `acciones`, `voz_habla` (`siempre`/`cuando_hablo`/`nunca`), `voz_tipo`, `voz_sistema`, `voz_velocidad`, `ventana_chat` (posición y tamaño) y `fijar_encima`. `guardar_json()` escribe a un `.tmp` y lo reemplaza (en Mac/Linux con permisos `600`). `cargar_ajustes()` detecta la clave en texto plano de la versión anterior para cifrarla. |
| 2. Clave con candado | `guardar_clave_segura()` / `leer_clave_segura()`. En Windows usa DPAPI (`CryptProtectData` con `ctypes`; se guarda `"dpapi:" + base64`). En Mac usa el Llavero (`security add/find/delete-generic-password`, servicio «Brooh IA»; se guarda `"llavero"`). Si no hay dónde cifrarla, la clave solo vive en memoria. |
| 3. Memoria | `Memoria`: `conversaciones.json` (hasta 100, de 300 mensajes cada una; cada mensaje guarda `rol`, `texto`, `cerebro`, `modelo`, `hora`, `mostrar` y `nota`), `perfil.json` (`nombre`, `estilo`, `idioma`, `sobre_mi`), `recuerdos.json` y `documentos/` (el texto de cada archivo + `lista.json`). `leer_documento()` lee PDF (pypdf), `.docx` (el XML del zip) y texto. `exportar()` y `borrar_todo()`. `instrucciones(memoria, cerebro)` arma el mensaje de sistema con el perfil, los recuerdos y los documentos (6.000 letras para la PC, 300.000 para la nube), y le explica que solo cuando le piden hacer algo en la PC propone una orden de la lista que entiende `brooh_acciones` con `[[HACER: orden]]` (el chat la muestra como botón; nunca se hace sola). `mensajes_para_cerebro(sistema, mensajes, cerebro)` elige la parte de la conversación que cabe (ver «Cómo piensa el cerebro»). `leer_documento_con_ruta()` + `guardar_documento()` leen los archivos en un hilo. |
| 4. Tu PC y cerebros | `revisar_pc()`: RAM, RAM libre, disco libre (carpeta de `OLLAMA_MODELS` o el usuario) y tarjeta gráfica (Windows: registro `{4d36e968…}` → `DriverDesc` y `HardwareInformation.qwMemorySize`; Mac: `sysctl`, chip M = memoria compartida). `CEREBROS` lista cada modelo con su descarga, `ram_min`, `ram_ideal` y `vram_ideal`. `que_tal_va()` devuelve `bien`/`justa`/`no`; `recomendar()` y `mas_pequeno_que()` eligen el modelo. También hay funciones para Ollama (`modelos_ollama`, `abrir_ollama`, `mantener_modelo`, `borrar_modelo`) y para Gemini (`modelo_nube`, que busca el `gemini-X-flash` más nuevo, y `probar_clave`). |
| 5. Enrutador | `elegir_cerebro(modo, local_listo, hay_clave, texto, letras_documentos)`. Lo privado (`es_privado`: palabras como contraseña o tarjeta, correos, números largos) va a tu PC. Lo difícil (`es_dificil`: más de 1.500 letras, documentos largos o palabras como «analiza» o «programa») va a la nube si hay clave. Si no, responde tu PC. |
| 6. Hilos | `Tarea` (corre una función y emite `listo`), `HiloRespuesta` (streaming de Ollama o Gemini con `http.client`; señales `trozo`, `terminado` con las palabras por segundo, `fallo` con un tipo de `ERRORES` y `despertando`; `detener()` corta la conexión en cualquier fase; `cortada` indica que llegó a `LARGO_MAXIMO`), `HiloDescarga` (`/api/pull`). `TraductorImagen`: traduce las líneas de una captura sin abrir el chat, por partes. Elige el cerebro: tu PC; la nube solo si ya la aceptaste y `es_privado()` dice que no. Si no hay cerebro, emite `fallo("sin_cerebro")` (o `"apagada"`). Pide una lista JSON, que lee `leer_traducciones()` (acepta también «1. …»). Las reglas y los arreglos vienen de `traduccion.py`. |
| 7. Núcleo | `NucleoIA(QObject)`: estado compartido y señales `cambio`, `avance`, `avance_voz` y `activacion`. Crea la `Voz` y el `Oido` solo cuando se usan (`voz`, `oido`) y descarga la voz natural o el oído (`descargar_voz`). Guarda los hilos vivos (`lanzar` / `_soltar_hilo`), vigila a Ollama cada 3 s mientras lo instalas, carga el modelo con la primera pregunta (`keep_alive` 2 min, `MANTENER_CARGADO`), lo libera (`keep_alive` 0, solo si `modelo_cargado()` lo ve en `/api/ps`; si no, pedirlo lo cargaría) y avisa si la memoria libre o la velocidad no alcanzan. |
| 8. Estilo y piezas | `calcular_paleta()` (a partir de los colores de Brooh) y `hoja_de_estilo()`, sin emojis. `pintar_brooh(pintor, rect, estado, t, mirar, apertura, nivel)` dibuja a Brooh en 8 estados (`normal`, `escuchando`, `pensando`, `hablando`, `feliz`, `error`, `curioso`, `dormido`); `cara_brooh()` e `icono_brooh()` lo guardan como imagen. `AvatarBrooh` lo anima (parpadeo, mirada que sigue al cursor; su reloj solo corre mientras se ve). `pintar_icono` dibuja los íconos de línea de los botones (`IconoBoton`). También: `Puntos` (pensando), `OndaVoz` (nivel del micrófono), `aparecer()` y `menu_bonito()`. |
| 9. Paneles | `PanelCerebro` (tu PC, tabla de requisitos, pasos de Ollama y descarga), `PanelNube` (guía para la clave), `PanelVoz` (cuándo habla, velocidad, voz del sistema y descargas de voz y oído con `FilaDescargaVoz`), `PanelTuPC` (RAM, disco, programas y limpieza; todo lo que borra o cierra pregunta), `PanelPrivacidad` (modo, preguntar antes de la nube, acciones en tu PC, desactivar) y `PanelSobreTi` («Lo que sé de ti», con pestañas). |
| 10. Asistente y Centro | `Asistente`: 3 pasos; «No, gracias» llama a `activar(False)` y no hace nada más. `CentroIA`: los ajustes en una ventana aparte (queda de respaldo); `ir_a(seccion)` acepta la clave (`cerebro`, `nube`, `voz`, `pc`, `privacidad`, `sobre_ti`). `AjustesIA`: los mismos paneles **dentro del chat**; con menos de 760 px las secciones pasan de la columna a una fila que se desliza (`acomodar()`), y los paneles se deslizan a lo ancho si no caben. |
| 11. Chat | `ChatIA`: ventana propia sin bordes (se arrastra por la `Cabecera`, `QSizeGrip` para el tamaño, alfiler para fijarla encima). Botones de ventana: `showMinimized`, `alternar_maximizar()` y `esconder()`; `changeEvent` quita el margen de la sombra al maximizar (`margen()`) y cambia el ícono. `vistas` (pila): 0 = la conversación, 1 = `AjustesIA` (se crea la primera vez); `mostrar_ajustes(seccion)` / `mostrar_chat()`, y `BroohIA.abrir_ajustes()` abre ahí. `acomodar_chat()` (en cada `resizeEvent`): con menos de 600 px «Recientes» se turna con la conversación (`cajon_abierto`), la cabecera esconde sus letras y el alfiler y `PildoraCerebro.compactar()` deja solo el punto; con menos de 430 px las sugerencias van en una columna. Arriba: `AvatarBrooh`, nombre, estado, `PildoraCerebro`, Ajustes y el menú ⋯. En medio, una pila: la pantalla de inicio (saludo y `SUGERENCIAS`) o la conversación (`MensajeBrooh`, `MensajeTu`, `TarjetaAccion`, `TarjetaMemoria`, `TarjetaDescargaVoz`). Abajo: avisos, acciones rápidas y `CampoChat` (crece hasta 5 líneas) con adjuntar, micrófono y enviar. `enviar_texto()` prueba primero `brooh_acciones.entender()`: si es una acción la hace al instante (o pide permiso), si no, pregunta al cerebro. Si la nube falla con `cuota`, `sin_internet` o `nube_caida`, repite la pregunta con tu PC. `reloj_liberar` suelta el modelo 30 s después de ocultarse. Si el cerebro no estaba cargado, `al_despertar()` muestra «Despertando mi cerebro…» al instante; si la respuesta tarda más de 2.5 s en empezar, `avisar_espera()` muestra «Pensando…» (o «Esperando a la nube…»). Si no hay `modelo_nube` guardado, usa `MODELO_NUBE_RESPALDO` y `NucleoIA.buscar_modelo_nube()` busca el más nuevo en un hilo. `Voz` y `Oido` guardan sus hilos en `hilos` hasta que terminan (un `QThread` borrado mientras corre tumba el programa); `HiloPiper` se puede parar con `parar`. |
| 12. Atajos | `AtajoGlobal(al_presionar, al_hablar)`: escribir (Ctrl + Shift + Espacio) y hablar (Ctrl + Alt + Espacio; en Mac, Option + Shift + Espacio). En Windows: `RegisterHotKey` y `WM_HOTKEY` en `nativeEventFilter`. En Mac: Carbon `RegisterEventHotKey` + `InstallEventHandler` y el id de cada atajo con `GetEventParameter` (con `ctypes`; sin permisos de accesibilidad). |
| 13. BroohIA | La puerta para `ventana_brooh.py`: `abrir(texto, escuchar)`, `hablar`, `abrir_asistente`, `abrir_ajustes(seccion)`, `aplicar_colores`, `usar_herramienta` y `cerrar`. |

### Cómo piensa el cerebro y tiempos límite
- **Opciones de Ollama** (`OPCIONES_LOCAL`, se mandan siempre para que no dependan de la versión de Ollama):
  `num_ctx` = `MEMORIA_DE_TRABAJO` (4096), `num_predict` = `LARGO_MAXIMO` (1024) y `temperature` 0.5. La nube usa
  `generationConfig` con `temperature` 0.5. Al despertar el cerebro y en `mantener_modelo()` también se manda
  `num_ctx`, porque con otro valor Ollama lo cargaría dos veces.
- **Historial con presupuesto** (`mensajes_para_cerebro`): el cupo es `MEMORIA_DE_TRABAJO − RESERVA_RESPUESTA (800)
  − instrucciones`, contado con `tokens_aprox()` (`LETRAS_POR_TOKEN` = 3, una cuenta de más a propósito). Entra
  siempre el último mensaje (si no cabe, solo su principio, y el chat lo avisa); luego los anteriores, del más nuevo
  al más viejo, hasta `MENSAJES_AL_CEREBRO` (12). De lo que no cupo, las últimas 6 preguntas se agregan como resumen
  a las instrucciones. La nube recibe los últimos `MENSAJES_A_LA_NUBE` (30).
- **Fases y tiempos límite** de `HiloRespuesta` (`fase`):

  | Fase | Qué pasa | Límite | Error |
  |---|---|---|---|
  | `despertando` | `/api/ps` no lo ve cargado: `/api/generate` lo sube a la memoria y emite `despertando` | `ESPERA_DESPERTAR` 180 s | `tardo_despertar` |
  | `esperando` | `/api/chat`, hasta la 1.ª palabra | `ESPERA_PRIMERA_PALABRA` 120 s | `tardo_respuesta` |
  | `escribiendo` | entre trozos (el socket cambia su tiempo límite) | `ESPERA_ENTRE_TROZOS` 30 s | `se_trabo` |
  | nube | hasta la 1.ª palabra y entre trozos | `ESPERA_NUBE` 45 s | `nube_lenta` (responde tu PC) |

  Otros errores: `sin_memoria` (Ollama dice «requires more system memory»), `ollama_cerrado`, `sin_modelo`.
- **Parar al instante:** `HiloRespuesta.conectar()` usa `http.client` (respeta el proxy del sistema para la nube)
  y guarda el socket desde que se conecta. `detener()` llama a `cortar_enchufe()`: `shutdown()` despierta la lectura
  en Mac/Linux y `socket.close(detach())` en Windows. Lo que ya escribió se guarda. `BroohIA.cerrar()` usa
  `detener()`, así que el hilo termina solo y nunca hace falta `terminate()`.

### Acciones en tu PC (`brooh_acciones.py`)
- `entender(texto)` → `Accion(tipo, titulo, hecho, datos, permiso)` o `None`. Normaliza el texto (`normalizar`:
  sin acentos ni palabras de cortesía) y reconoce hora y fecha, música, volumen, herramientas de Brooh
  (`enfoque`, `captura`, `pdf`), memoria y limpieza, bloquear, buscar en YouTube o Google y abrir (`SITIOS`,
  `APPS`, `CARPETAS`).
- `hacer(accion)` → `(ok, mensaje)`. `abrir_app` busca en Windows el comando conocido, luego los accesos del menú
  Inicio y del Escritorio (`.lnk`) y las apps de la Tienda (`Get-StartApps`); en Mac usa `open -a`.
  `cambiar_volumen` y `tecla_musica` usan las teclas multimedia (Mac: AppleScript).
- `estado_pc()` agrupa los procesos por programa (`psutil`); `cerrar_programa` pide cerrar sin forzar.
  `medir_limpieza()`, `borrar_temporales()` (más de 24 h), `vaciar_papelera()` y `borrar_archivos_de_brooh()`.
- Regla: abrir y buscar se hace al instante; cerrar o borrar lleva `permiso=True` y el chat pregunta antes.

### Voz y oído (`brooh_voz.py`)
- `Voz(QObject)`: `decir`, `callar`, `nivel()`. Con la voz natural corre Piper (`HiloPiper`: `piper.exe` con el
  texto por stdin y un `.wav` que suena con `QMediaPlayer`; `envolvente()` da el nivel para animar la boca). Si
  no, usa `QTextToSpeech` (winrt / darwin, voz en español). `limpiar_para_voz()` quita Markdown y código.
- `Oido(QObject)`: graba con `QAudioSource` (16 kHz, mono) y detecta el silencio (mide el ruido en los primeros
  0.4 s; termina tras 1.3 s callado, 7 s sin hablar o 25 s en total). `HiloWhisper` transcribe con
  `faster-whisper` (modelo `base`, CPU, int8), cargado una sola vez.
- `HiloDescargaVoz(que)`: descarga la voz (`voz`: Piper + `es_MX-claude-high`, ~85 MB, solo Windows) o el oído
  (`oido`: `Systran/faster-whisper-base`, ~145 MB) a `~/.brooh/voz/`, escribe a `.parcial`, renombra al
  terminar y revisa que el zip no escriba fuera de su carpeta.
## Metas, progreso y Brooh vivo (secciones 7 y 9)
- `~/.brooh/metas.json`: lista de metas (`id`, `nombre`, `color`). Cada tarea guarda `meta` (id o `None`).
- `~/.brooh/progreso.json`: `enfoque` {día: minutos}, `hechas` {día: n}, `xp`. `calcular_racha` cuenta días
  seguidos con enfoque o tareas hechas; `nivel = xp // XP_POR_NIVEL + 1`.
- `Brooh.registrar(tipo, cantidad)` suma progreso y XP y lanza burbujas/confeti al subir de nivel o de racha.
- `filtro_tareas`: `"midia"`, `"todas"` o el id de una meta (`tareas_pendientes`).
- Burbujas: `decir(texto, segundos, importante)` con límite de 25 s; `pintar_burbuja` con resorte.
- Confeti: partículas con gravedad (`lanzar_confeti`, `mover_confeti`, `pintar_confeti`).
- Tablero: `zonas_tablero` / `pintar_tablero` en la pantalla de inicio cuando no hay música.
- Pantalla `respirar`: `CICLO_RESPIRAR` (4/2/6 s, 5 ciclos) y `fase_respirar`.
- Ritmo `"cinco"` (5 min, 1 sesión) en `RITMOS` para «Solo 5 minutos»; no se guarda en la configuración.
## Modo enfoque (secciones 7 y 9)
- `~/.brooh/enfoque.json`: `temas` {clave: nombre, minutos, plan, ultima, ultimos_min, quedaste} y `sesiones`
  [{clave, fecha, min}] (últimas 500). `clave_tema` quita tildes y símbolos; `entender_enfoque` saca la duración
  y el verbo del texto («estudiar matemática 1 hora» → «Matemática», 60).
- Pantallas de Brooh `enfoque` («¿Qué vas a hacer?») y `enfoque_fin` («¿En qué te quedaste?»), con `campo_enfoque`.
- **v30:** la sesión ya no usa la isla aparte. `SesionEnfoque` (reloj, pausas, distracción y luz) vive en
  `Brooh.sesion`; `revisar_sesion` se llama en cada paso, `terminar_sesion` guarda y abre `enfoque_fin`.
  Dibujo: `pintar_pildora` (dormido), `pintar_enfoque_vivo` y `pintar_anillo_3d` (despierto).
- **v31:** la sesión se ve como la 4.ª isla (`vis_enf`, `ext_enf`, `enf_abierta`, `rect_isla_enf`,
  `zonas_isla_enf`, `pintar_isla_enf`; orden 3 en `plegado` y rayita `enfoque`). Config `lado_enfoque`
  (`izquierda` | `derecha`). `VENTANA_ANCHO` = 1400. Borrar tema: zonas `tema_x_*`, `e_deshacer` y
  `tema_borrado` (6 s).
- **v33:** `clasificar_ventana(titulo, programa)` es estricta y ya no usa el tema: `PALABRAS_DE_OCIO`
  (gana siempre), `PALABRAS_DE_ESTUDIO`, `SITIOS_DE_VIDEO`, `JUEGOS_PROGRAMAS` y `juego_en_pantalla()`.
  `tiene_palabra` busca palabras completas («mario» no salta en «mariposa»). Permiso solo para `duda`.
- **v32 (escudo):** `clasificar_ventana(titulo, tema)` → `ok` | `distrae` | `duda` con `ENTRETENIMIENTO`
  y `PALABRAS_DE_ESTUDIO`; `ventana_adelante()` (hwnd, título, programa); `cerrar_distraccion` envía Ctrl+W
  solo si la ventana sigue al frente con el mismo título y es un navegador (`NAVEGADORES`), si no la minimiza.
  `Brooh.revisar_distraccion` (cada segundo), `AvisoDistraccion` (tarjeta sin foco), `respuesta_aviso`.
  `SesionEnfoque.aviso`, `permitidos`, `cerradas`. Config `cerrar_distracciones`.
- Luz: `FRANJAS`, `franja()`, `INTENSIDADES`, `VentanaFoco.poner_luz`; config `luz_enfoque`,
  `intensidad_enfoque`, `brooh_calido`. `aplicar_calidez` y `preparar_imagenes` (imágenes al tamaño exacto
  según `devicePixelRatioF`, con los ojos teñidos de noche).
- (Antes) `IslaPomodoro.empezar_sesion(tema, clave, minutos)`: una sola sesión; `revisar_enfoque` en cada paso lanza las
  pausas (`PAUSAS_CUIDADO` cada `MINUTOS_ENTRE_PAUSAS`), revisa distracciones (`titulo_ventana_adelante` +
  `DISTRACCIONES`) y la pantalla completa, y anima los bordes.
- `VentanaFoco`: una ventana por monitor, `WindowTransparentForInput`, degradado radial azul y
  `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` para no salir en capturas. Lista global `_FOCOS`.
- Al cerrar la isla, `Brooh.al_terminar_enfoque` guarda la sesión y `al_cerrar_isla` abre `enfoque_fin`.
- `TAREAS_ACTIVAS = False`: Tareas y entregas en pausa (no se cargan ni se guardan tareas).

## Pulido v34
- Isla «Abrir música»: `isla_iniciar_visible`, `rect_isla_iniciar`, `pintar_isla_iniciar`, `iniciar_musica`,
  zona `mus_iniciar`. Config `ultima_app_musica`; `reproducir_al_abrir` manda «pausa» (alternar) cuando
  la app aparece en pausa.
- Ritmo: `actualizar_golpe` corre con cualquier estilo; `pintar_latido_isla` (en `pintar_fondo_isla` y la isla
  de música); la barra late con `golpe`.
- Expresiones nuevas en `EXPRESIONES`: `disfrutando`, `guino` (`ms_guino`), `emocionado`, `enfocado`.
- Clic: `rebote` (pop al soltar, en `accion`), botones presionados (`mouse_presionado` + `zona_presionada`),
  `pintar_boton_relieve(..., zona=)`, `pintar_interruptor` (perilla con `perillas`).
- Rendimiento: medidores con `pintar_anillo_3d(..., aura=False)`.

## v35: presentación, vistas y Mac
- `IntroBrooh`: ventana sin bordes del tamaño de la pantalla; dibuja la presentación según el tiempo
  (`DURACION` 3.4 s) y llama a `al_terminar` (muestra Brooh y saluda). Se omite si hay algo en pantalla completa.
- Vistas: `VISTAS_ISLA`, `ANCHOS_ISLA`, config `vista_islas`; `ancho_isla()` animado (`animar_vistas`);
  barrita `pintar_barra_vista` / `zonas_barra_vista` (zonas `vis_menos_*` y `vis_mas_*`).
- Mac: `ES_MAC`, `applescript()`, `LectorMusicaMac` (reemplaza a `LectorMusica`), `ventana_adelante_mac`,
  `cerrar_distraccion_mac`, `AGENTE_MAC` (LaunchAgent), `siempre_visible_en_mac`, `arriba_de_la_pantalla`.

## Conversión en Mac
- `APPS_APPLE` (word→Pages, powerpoint→Keynote, excel→Numbers), `app_apple_instalada` y
  `convertir_con_apps_apple` (AppleScript `open` + `export … as PDF`). En `convertir_varios`, en Mac se usa
  después de LibreOffice.

## Ventanas de Ajustes y Políticas (1.0 Beta 2)
- `VentanaPintada`: base de las ventanas propias (tarjeta de vidrio con sombra, arrastre por el título, ✕ y
  `Esc`, botones con relieve que se hunden y hacen "pop"). Cada subclase define `zonas()`, `al_tocar()` y
  `pintar_contenido()`.
- `VentanaAjustes`: secciones (`SECCIONES`) y filas por sección (`filas()`): `interruptor`, `segmentos`,
  `boton` o `texto`. Cada cambio llama a `Brooh.aplicar_ajuste(clave, valor)`, que guarda la configuración y
  enciende/apaga lo que haga falta.
- `VentanaPoliticas`: la bienvenida. Se muestra antes de arrancar si `config["politicas"] != POLITICAS_VERSION`.
  Es una lista de pasos (`PASOS_PRIMERA_VEZ`: hola, aspecto, privacidad, permisos, ia, politicas; o
  `PASOS_ACTUALIZACION`: novedades, politicas si ya había aceptado una versión anterior). `ir()` cambia de paso
  con `k_paso` (entra deslizándose) y `pintar_<paso>()` dibuja cada uno. En «aspecto», `cambiar_estilo()`
  aplica el tema al instante; `colores_de_estilo()` y `pintar_ojos_con()` dibujan la vista previa de cada estilo.
  `quiere_ia` se lee en `__main__` (`ofrecer_ia`) para abrir Brooh IA después de la intro.
- **Escala:** `config["escala"]` → `QT_SCALE_FACTOR` (0.85 / 1.0 / 1.25 / 1.5), fijado en `__main__` antes de
  crear `QApplication`; `reiniciar_brooh()` relanza el programa.
- **Arranque:** `IntroBrooh(al_terminar, preparar)` se muestra primero y construye `Brooh()` 80 ms después; el
  tiempo de construcción no cuenta para la animación y la salida espera a que termine.

## Manual, estilos y vistas (1.0 Beta 2)
- `PAGINAS_MANUAL`: lista de páginas `(título, [párrafos])` («• » viñeta, «» » subtítulo). `VentanaManual`
  (hereda de `VentanaPintada`) muestra dos hojas por pliego; `giro` anima la hoja que se dobla y `abre` la
  apertura del libro.
- Estilos: ver «Temas y estilos». `acento_de_luz()` da el color del enfoque según el estilo (en Estándar,
  el de la hora). `dibujar_simbolo()` dibuja ⏮ ⏯ ⏭ ■ − + con formas (no depende de la fuente).
- Islas siempre visibles: `empuje_islas()` las corre a los lados cuando Brooh despierta, `pintar_islas()` las
  dibuja sin depender de `sueño`, y `piezas_islas()` las suma a la máscara despierto/animando. `ALTOS_ISLA`
  da el alto por vista; `pintar_mucho_*()` dibuja la vista Mucho de cada isla.
- Vistas de islas: `rect_barra_vista()` crece hacia afuera del mando y evita los botones rápidos;
  zonas `vis_<isla>_<0|1|2>`.
- Enfoque: `zonas_enfoque()` (`e_menos`, `e_mas`, `dur_25/45/60`, `e_empezar`), `PASOS_MINUTOS` y
  `pintar_boton_redondo()` (botón-esfera 3D).

## Sonidos (1.0 Beta 2)
- `_timbre(paquete)` define el "instrumento" de cada paquete (`PAQUETES_SONIDO`: suave, burbuja, madera,
  cristal, tecla); `_recetas(paquete, volumen)` arma `clic`, `tic`, `encender`, `apagar` y `exito`; `_onda()`
  los convierte en WAV (con entrada y salida suaves) dentro de `~/.brooh/sonidos/`, uno por paquete y volumen.
- `Sonidos.sonar(nombre)` reproduce con lo que ya trae el sistema: `winsound` (Windows) o `NSSound` (Mac). No
  usa QtMultimedia. Respeta `config["sonidos"]` y No molestar.
- `Brooh.accion()` y `VentanaPintada.mouseReleaseEvent()` suenan con `sonido_de(zona)`.

## Datos
| Archivo | Uso |
|---|---|
| `~/.brooh/config.json` | Configuración (`CONFIG_BASE` define los valores por defecto) |
| `~/.brooh/brooh.log` | Registro: acciones, conversiones y errores |
| `~/.brooh/ia/` | Brooh IA: `ajustes.json` (la clave va cifrada o en el Llavero), `conversaciones.json`, `perfil.json`, `recuerdos.json` y `documentos/` |
| `~/.brooh/voz/` | Descargas opcionales de voz: `piper/` (programa y voz natural), `whisper-base/` (el oído) y `audios/` (los `.wav` que se generan al hablar) |
| Registro `HKCU\...\Run\Brooh` | Inicio automático con Windows |

## Dependencias
| Paquete | Para qué |
|---|---|
| PySide6 | Interfaz, dibujo, hilos, bandeja |
| PyInstaller | Construir el `.exe` (solo para desarrollo) |
| pypdf | Unir, dividir, rotar y contraseñas |
| cryptography | Contraseñas seguras (AES-256) |
| winrt-Windows.Media.Control | Leer y controlar la música (control de medios de Windows) |
| pycaw, comtypes | Volumen y medidor de sonido por app |
| psutil | CPU, RAM, disco y red (isla Rendimiento) |
| pywin32 | Contadores de GPU (`win32pdh`) |
| winrt-Windows.Media.Ocr (+ Graphics.Imaging, Storage) | Leer texto de capturas (OCR de Windows) |
| PresentMon (programa externo) | FPS en Modo juego (se descarga al activarlo) |
| mammoth, openpyxl, python-pptx | Convertidor incluido: Word, Excel y PowerPoint a PDF sin programas externos |
| certifi | Certificados HTTPS (clima) en la app empaquetada de Mac |
| pyobjc (Cocoa, Vision, Quartz) | Mac: ventanas en todos los escritorios, OCR y permiso de grabación de pantalla |
| LibreOffice, Microsoft Office, Pages/Keynote/Numbers | Convertir documentos (opcionales; se usan si están) |
| faster-whisper (+ ctranslate2) | El oído de Brooh IA: voz a texto en tu PC (modelo `base`, MIT) |
| PySide6 QtMultimedia / QtTextToSpeech | Micrófono, reproducir la voz natural y voz del sistema |
| Piper (programa externo, opcional, Windows) | Voz natural de Brooh IA; se descarga desde Brooh. Voz `es_MX-claude-high` |
| Ollama (programa externo, opcional) | Cerebro local de Brooh IA; el modelo se descarga desde Brooh. Modelos: `qwen2.5` 1.5b/7b/14b (Apache 2.0) y `llama3.2:3b` (Llama 3.2 Community License) |
