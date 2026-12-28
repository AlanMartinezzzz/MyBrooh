# Arquitectura

## Resumen
Brooh es una aplicación de escritorio en **Python** con **PySide6** (Qt 6). El código está en `Brooh/`,
repartido en módulos por tema. `main.py` solo arranca Brooh (bienvenida, saludo y ventana). La IA vive
aparte, en `brooh_ia.py`, con dos ayudantes: `brooh_acciones.py` (acciones en tu PC) y `brooh_voz.py`
(voz y oído) (ver «Brooh IA»).

### Módulos
Están en **capas**: cada módulo importa a los de arriba con `from <módulo> import *` y nunca a uno de abajo,
así que no hay importaciones circulares.

| Módulo | Contenido |
|---|---|
| `comun.py` | Librerías de Python y Qt, `CARPETA` (imágenes) y `ARCHIVO_PRINCIPAL` (ruta de `main.py`) |
| `ajustes.py` | Sección 1: tamaños, tiempos, `VERSION`, archivos de datos, `FORMATOS`, `INVENTARIO` |
| `utilidades.py` | Secciones 2 y 5: `mezclar`, `limitar`, `suave`, posiciones (`rect_en_pantalla`, `BARRA`), `preparar_registro`, `sin_ligaduras` (para que el texto de un PDF se pueda buscar) |
| `temas.py` | `TEMAS`, estilos, `aplicar_tema`, `color_ventana`, `aplicar_calidez`, `registrar_tema`, `publicar_tema` |
| `sistema.py` | Ventanas en Mac y sección 4: iniciar con Windows (`winreg`) o Mac (LaunchAgent) |
| `config.py` | Sección 3: `cargar_config` (ignora valores de otro tipo, ver `tipo_correcto` y `TIPOS_SI_VACIO`), `guardar_config` (migra nombres viejos) `leer_json` (da el valor de defecto si el archivo no existe, está dañado o trae otro tipo de dato) y `escribir_json`, con la que se guarda todo: `.tmp`, `fsync` y cambio de nombre. `leer_texto` abre textos en UTF-8, UTF-16 o el formato viejo de Windows |
| `herramientas_pdf.py` | Sección 6: `convertir_varios`, `dividir_pdf`, `rotar_pdf`, `pdf_a_imagenes`, `HiloTrabajo`... |
| `dibujos.py` | Sección 6b: `pintar_icono`, `pintar_ojos` (los usan Brooh y la ventanilla) |
| `luces.py` | La luz de las islas: su orilla encendida y lo que se mueve abajo en cada material |
| `salidas.py` | Cómo se va y regresa Brooh en cada material: `Foto`, `guardar_pieza()`, `pintar_enrollado()`, `pintar_puerta()` y la clase `Salidas` |
| `despertar.py` | Cómo se arma la pantalla al despertar en cada material: `medida()` y `pintar_abrirse()` |
| `sonidos.py` | `Sonidos`: un instrumento por apariencia, hecho con matemáticas |
| `captura.py` | Captura inteligente: recorte de pantalla, OCR (`LectorTexto`, guarda cada línea con su caja en `lineas`) y `pintar_traduccion()` (pinta la traducción en el lugar de cada línea) |
| `traduccion.py` | Traducir una captura: el system prompt (`INSTRUCCIONES_TRADUCTOR`) y los arreglos de antes (`preparar_textos`) y después (`terminar_traducciones`). Funciones puras; las usa `TraductorImagen` |
| `enfoque.py` | Modo enfoque, distracciones y tu progreso |
| `recados.py` | Lo que Brooh entiende sin cerebro ni Qt: fechas, tareas y avisos (`recado()`), preguntas por pendientes (`pregunta_pendientes()`, `lo_que_toca()`), cuenta de días, lo que cuentas de ti (`hechos_de()`), buscar en charlas y lo que no era para él (`no_era_para_mi()`, `son_letras_al_azar()`) |
| `seguridad.py` | Ayudantes de seguridad: escapar AppleScript/PowerShell (también las comillas de Word ’ ‘), enlaces seguros (sin caracteres de control; `mailto` solo con to, cc, bcc, subject y body), huellas SHA-256 y claves con candado (DPAPI / Llavero). `brooh_acciones.abrir_direccion` nunca abre extensiones de `EXTENSIONES_PROGRAMAS`; `config.tipo_correcto` descarta ajustes de otro tipo |
| `actualizaciones.py` | Versiones nuevas. `HiloActualizacion` consulta la lista oficial de GitHub una vez al día; el resultado queda en `Brooh.version_nueva` y Ajustes → Acerca de Brooh lo muestra. **Actualizar** usa `HiloInstalar` → `preparar_version`: baja el `.zip` del sistema y su `.sig` a `.brooh-nuevo/` junto a la instalación, comprueba la firma Ed25519 (`firma_valida`, sobre versión + nombre + SHA-256, contra `LLAVE_PUBLICA`), revisa que no escriba fuera de su carpeta y extrae (`ditto` en Mac). `lanzar_cambio` deja un ayudante (PowerShell en Windows, `sh` en Mac) que espera a que Brooh se cierre, renombra la carpeta vieja, pone la nueva, abre Brooh y borra la vieja; si falla, regresa la anterior. Sin firma o sin permiso para escribir (`se_puede_actualizar`), la fila ofrece Descargar, que abre `URL_PAGINA_DESCARGA` |
| `firmar.py` | Herramienta del autor, no va dentro de Brooh: crea la llave (DPAPI) y firma los `.zip` de cada versión |
| `ayuda.py` | `ver_video()` (abre los videos de ayuda de `web/videos/`, que van dentro del instalador; si faltan, abre la página), `Demo` (animaciones dibujadas), `GloboAyuda` (la demo del «?»; sale tras 500 ms con el mouse encima, `ms_sobre_ayuda`) |
| `medios.py` | Lo que suena o se ve en la computadora: `que_hay()`, `controlar(que)`, `que_estas_viendo()` y `salida_de_sonido()`; `bajar_lo_demas(si)` baja las otras apps mientras Brooh te oye |
| `islas.py` | Sección 9: islas (música, clima, rendimiento, modo juego) |
| `bajos.py` | `Oido` (los graves de 40 a 150 Hz con FFT de numpy: `bajo` de 0 a 1 y `bombos`) y `LectorBajos` (hilo con WASAPI «loopback» por pycaw/comtypes; escucha las bocinas, no graba) |
| `microfono_original.py` | `MicrofonoOriginal`: hilo que lee el micrófono sin los filtros de Windows (WASAPI «raw», 16 kHz, mono). `Bocinas` guarda lo que suena, acomodado por la hora de Windows. También tiene `IAudioCaptureClient`, que usa `bajos.py` |
| `sin_video.py` | `quitar_lo_que_suena(oyo, sono)`: resta de lo que oyó el micrófono lo que salía por las bocinas (numpy) |
| `ventanas.py` | `VentanaPintada` (base de vidrio), `VentanaManual`, `VentanaAjustes`, `reiniciar_brooh` |
| `comandos.py` | `COMANDOS` y `Comandos`: la cápsula de comandos rápidos |
| `cuadros.py` | `Cuadro`: preguntas y avisos con Brooh asomado; `Calendario` |
| `bienvenida.py` | `VentanaPoliticas` (bienvenida por pasos) y `VentanaConTarjetas`, su base, que comparte con «Primeros pasos» |
| `primeros_pasos.py` | `PASOS` y `VentanaPrimerosPasos`: la lista que acompaña a alguien nuevo |
| `ventanilla.py` | Sección 8: clase `Ventanilla`, el 3er modo de Brooh (opciones + vista previa) |
| `estirar.py` | `BordesParaEstirar`, `Estiron`: estirar ventanas sin marco desde sus orillas |
| `personajes.py` | `pintar_mini()`: los siete personajes, dibujados con cuadritos |
| `presentador.py` | `Presentador`: la pantallita de Brooh con sus ojos y sus puñitos; saluda, se despide y da el recorrido |
| `recorrido.py` | `Recorrido`: Brooh enseña cada herramienta como en un juego retro, con caja de diálogo |
| `actor.py` | `Actor`: Brooh en persona; saluda al entrar, viaja a las ventanillas y se despide |
| `mini_brooh.py` | `MiniBrooh`: ventana transparente que acompaña a otra y sigue sus movimientos con `eventFilter` |
| `libreta.py` | `Libreta` y `Hoja`: carpetas, guardado, búsqueda y `adivinar()`. Sin nada de pantalla |
| `hoja.py` | `Mesa`: la hoja abierta (páginas, texto, tinta y `hacer_pdf()`) |
| `ventana_libreta.py` | `VentanaLibreta`: materias, Tareas y Apuntes, barra con pestañas, soltar tareas, entregar y repasar |
| `celular.py` | `Recibidor` (servidor HTTP de la red local que solo recibe) y `VentanaCelular` (el QR con segno y lo que llegó) |
| `piezas_lado.py` | El cuerpo de Brooh en un costado: junta las piezas de `Frames/lado/`, con sus luces, sus ojos, su movimiento y sus medidores |
| `en_vivo.py` | `EnVivo`: la plática en vivo con Gemini (conexión, micrófono y bocina) |
| `arriba.py` | `Arriba`: Brooh y sus islas arriba de la pantalla, en un solo objeto por apariencia, y la placa donde platica. Junta las piezas de `Frames/arriba/` |
| `hablando.py` | `Hablando`: Brooh contesta desde su lugar (enjambre, corona, lo que se dice y sus botones) |
| `costado.py` | `Costado`: Brooh en un costado, todo parado (riel de islas, selector y pantalla despierta) |
| `agenda.py` | `Agenda`: lee los calendarios conectados (iCal), los guarda y los junta con las tareas. Sin nada de pantalla |
| `ventana_agenda.py` | `VentanaAgenda`: el mes, lo que sigue y conectar un calendario |
| `correo.py` | `Correo`: lee los importantes de Gmail por IMAP, la lista y el aviso animado |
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
2. Mueve `self.apertura` (0 = dormido, 1 = despierto) a paso parejo con `acercar()` y el tiempo real desde el cuadro anterior (`self.pasaron`): dura lo mismo en cualquier PC. El ritmo lo pone cada material (`despertar.py`).
3. Actualiza la **máscara** (`setMask`) para que los clics fuera de la isla pasen a las ventanas de abajo.
4. Avanza el inventario (`inv_ms`), el brillo y las sacudidas de las casillas, y el parpadeo del mando.
5. Pide redibujar con `update()`; dormido redibuja menos para ahorrar batería.
6. `elegir_paso()`: dormido y sin nada que se mueva (`SE_MUEVEN`), el reloj pasa de 12 a 36 ms. Por eso el tiempo se
   cuenta con `self.ms_paso`, y lo que toca «cada N pasos» se pregunta con `self.cada(N)`, nunca con `%`.

## Brooh dormido
Cuando `self.apertura` es casi 0, `paintEvent` llama a `pintar_dormido()`: su aparato, sus islas, sus ojos, sus «z» y su luz.
- **La luz del mouse:** `luz_del_mouse(pintor, rect)` da en qué punto de la pieza cae (pasado a las medidas del pintor con
  `worldTransform().inverted()`) y qué tanto se ve: 1 encima y 0 a 90 px de su orilla. `luz_de_filo()` (`luces.py`) trae los dos
  degradados, el del borde y la bruma de adentro. `pintar_reflejo()` los pone en cada isla, en la cara de Brooh y en la pantalla
  despierta (×0.6). Con el mouse cerca, `elegir_paso()` no baja el reloj, para que la luz no vaya a saltos.
- `pintar_ojos_dormidos()`: los ojos cerrados, que respiran con `sin(t)`; en Abismo se entreabren al acercar el mouse.
- `lugares_z()`: por dónde suben las «z» y las notas.

La variable `sueño = 1 - limitar(apertura * 3)` hace la transición: el aparato se desvanece y la pantalla aparece.

## Brooh arriba (`arriba.py`)
`Arriba` es otra de las clases de las que hereda `Brooh`. Dormido arriba, él y sus islas forman un solo objeto por material: mesa de arcade
(Original), control remoto (Estándar), reloj de pulsera (Relieve), reloj de madera (Analógico), farol en su cadena (Abismo) y dintel
de piedra (Ruinas).
- **Piezas:** `Frames/arriba/`, con sus medidas en `piezas.json` (las hace `diseño/generar_arriba.py`). `Plancha` extiende `Armado`:
  `estira()` deja quietas las esquinas; `corta()` recorta la barra y funde su punta, para que la madera y la piedra no se
  estiren; `tejida()` repite la correa y la cadena. `pintar_pieza()` las guarda con `dibujo_guardado` y, si el lugar es más chico
  que las esquinas, encoge toda la pieza (`encoge()`). `pintar_fija()` pone las que no cambian de tamaño, giradas si hace falta.
- **La barra:** `barras()` va de la primera a la última isla que se ve (`islas_en_la_barra()`) y se acorta al guardarlas. Al despertar son
  dos pedazos, uno a cada lado de la pantalla. Se dibuja en las medidas de las islas (`ESCALA_ISLAS`).
- **Las islas:** `pintar_fondo_isla()` usa la pieza `isla` cuando es compacta y la cambia por `marco` al crecer. Con `isla_sola` (Brooh enrollado o
  sacando cosas de su maletero) lleva siempre su marco. En Analógico la hora compacta va en papel: `tinta_isla()` da su color.
- **Su cara:** `CARAS` dice, por material, a qué altura va y qué tan grande es, dormido y platicando. `cara_arriba()` mezcla las dos con `voz_viva`.
- **La placa:** `meta_placa()` calcula cuánto debe medir con lo que se dice y `animar_placa()` la lleva ahí de a poco. Mientras habla solo crece.
  `lugares_placa()` acomoda el texto, la ×, el globito y Sí/No. `piso_islas()` la baja si las islas son altas.
- **Enrollado:** `pintar_cuerpo_ceja()` dibuja la cejita y, al platicar, la estira como cápsula. Con islas sueltas a la vista, la cápsula baja debajo de ellas.
- Pruebas: `prueba_arriba.py`.

## Brooh despierto (la pantalla)
- `despierto_base.png` (pre-generado): la pantalla de vidrio con su sombra, borde y reflejo.
- `pintar_barra()` dibuja la barra (`BARRA`: zona, ícono, x, nombre) y `pintar_pantalla()` el contenido.
- `rect_en_pantalla(x0, y0, x1, y1)` ubica rectángulos dentro de la pantalla (x = 0 es su borde izquierdo).
- **Despertar** (`despertar.py`): mientras se abre, la pantalla es una `Foto` que se corta, se dobla o se estira según su material.
  - `medida(a)` da el (a lo largo, hacia adentro) visible para una `apertura`; de ahí salen el empuje de las islas y el dibujo.
  - `pintar_abrirse()` arma la foto. Desde `ARMADA` se dibuja viva; `pintar_viva()` hace el cambio de a poco, para que no brinque.
  - `pintar_encendido()` lleva una luz del centro a las orillas y `pintar_botones_barra()` enciende los botones a su paso.
- **Ojos que viajan:** mientras `ojos_de_viaje()`, los ojos los pinta solo `pintar_ojos_de_viaje()`, entre
  `lugar_ojos_dormido()` (arriba, `ojos_arriba()`; en un costado, `lugar_ojos()` de `piezas_lado.py`) y `ojos_despiertos()`. La
  ventanilla empieza con los suyos en `ojos_en_tu_pantalla()`.
- La máscara sale de la forma de la pantalla: los clics de afuera pasan a las ventanas de abajo. Mientras se abre cubre todo su lugar, para que no se corte ninguna luz.

## Salidas y regresos (`salidas.py`)
- Cada material tiene un gesto y lo repite al enrollarse, al despertar, al platicar y al cerrarse: `laca` línea de luz, `vidrio` gota, `relieve` correa, `tela` acordeón, `abismo` cadena y `piedra` bloques.
- Lo que se mueve no se vuelve a dibujar. `retratar()` le toma una `Foto` y los gestos cortan, doblan y estiran pedazos de ella. Las fotos se borran al terminar.
- Se mide a lo largo de la orilla (x) y de la orilla hacia adentro (y). `a_lo_largo()` lo acomoda en la ventana: el mismo código sirve arriba y en los dos costados.
- `k` camina pareja de 0 a 1 y cada parte usa su tramo: `lineal()`, `tramo()` (arranca y frena suave), `pasa()` (se pasa un poquito) y `tres()` (en tres tiempos). Las duraciones están juntas al principio del archivo.
- **Enrollar:** `pintar_enrollado()` guarda las islas de afuera hacia él y convierte su aparato en la pestaña. `pintar_ojos_enrollandose()` lleva sus ojos sin apagarlos.
- **Platicar:** `pintar_ola()` recorre la barra y `pintar_placa_saliendo()` baja la placa. En `hablando.py`, `pintar_vuelo()` deshace sus ojos en las luces de la esfera.
- **Cerrar y abrir:** `foto_isla()`, `guardar_pieza()`, `cometa()` y `pintar_puerta()` son de las escenas de `actor.py`.
- **Dormido:** `pintar_suenos()` dibuja las z con su respiración o, con música, las notas que siguen a los bajos (`pintar_zeta()` y `pintar_nota()`, en `dibujos.py`).

## Brooh en un costado
`config["lugar"]` es `"arriba"`, `"izquierda"` o `"derecha"` (`lugar()` y `al_lado()`); `config["altura_lado"]` guarda el
centro de Brooh en el monitor (`None` = a media altura). En un costado cambia:
- **Dónde está:** `costado.py` tiene la clase `Costado`, de la que hereda `Brooh`. Ahí viven las medidas (`ABIERTAS_LADO`, y
  `DISCO`, `RELOJ` y `AGUJA`: dónde va cada texto), los lugares y los dibujos parados. En `ventana_brooh.py` cada función pregunta primero `al_lado()`.
- **La ventana** mide `ANCHO_LADO` (560) × `ALTO_LADO` (800, o lo que quepa) y va pegada a la orilla de `area_lado()`
  (`availableGeometry`: sin barra de tareas ni Dock). `aplicar_posicion_lado()` guarda en `centro_lado` a qué altura de la
  ventana duerme Brooh. `borde_lado()` es la orilla dentro de la ventana.
- **Un solo cuerpo:** dormido, Brooh y sus islas forman un objeto por material (`CUERPOS`, en `piezas_lado.py`): arcade
  (Original), control remoto (Estándar), reloj de pulsera (Relieve), reloj de péndulo (Analógico), farol (Abismo) y pilar
  (Ruinas). `MEDIDAS_PIEZA` da sus medidas y `ALTOS_LADO`, el alto de cada isla en sus tres vistas.
- **Piezas:** como el alto cambia con las islas, no hay una imagen por apariencia sino pedazos (`Frames/lado/`, con sus
  medidas en `piezas.json`). `Armado` los junta en una imagen del doble de fina: `pon()` una pieza fija, `estira()` solo el
  centro (las esquinas no se deforman), `repite()` la correa, la malla y la cadena, y `tira()` recorta la piedra. Se
  escriben como si la orilla fuera la derecha (x = 100); `al_lugar()` las refleja en la izquierda. Los textos, la portada y
  los números se dibujan aparte, así que nunca salen al revés.
- **Lo que se mueve** va encima del cuerpo guardado: `pintar_vivo_detras()` (palanca, segundero, farol), `pintar_pesa()` (el
  péndulo) y `pintar_luces()`.
- **Tramos:** `acomodo_lado()` da el ancho, los remates de arriba y abajo, y una lista de `Tramo`: el pedazo del cuerpo de
  Brooh y de cada isla. Cada uno empieza donde termina el anterior, así no se pueden encimar. `peso` va de 0 a 1 según
  cuánto asoma la isla: al guardarse, su tramo se encoge y el cuerpo se cierra. Si no cabe a esa altura, sube o baja entero.
  `riel()` da la caja de cada pieza (de ahí salen los `rect_isla_*`) y `rect_pieza_lado()`, el cuerpo completo.
- **Ojos con música:** `PASOS_OJOS` (`piezas_lado.py`) tiene tres pasos por estilo de `baile()`. Cada paso es una función que
  devuelve una pose: lugar, giro, curva, qué tanto abre cada ojo, desnivel y escala. `pega_bombo()` anota cada bombo y
  cambia de lado; `mover_ojos_con_musica()` elige el paso (otro cada 8 bombos u 8 segundos) y acerca `pose_ojos` a él.
  `baila_k` (0 a 1) dice qué tanto bailan. `lugar_ojos_dormido()` los mueve y `pintar_ojos_cerrados()` dibuja la pose.
  Para agregar un paso basta otra función en la lista de su estilo. Arriba usa lo mismo: `pintar_ojos_dormidos()` cambia la
  imagen de sus ojos por la pose mientras `baila_k` sube.
- **Islas sueltas:** con Brooh enrollado, o cuando el personaje las lleva, cada isla cierra sus propias orillas; `SUELTO`
  es lo que sobresalen.
- **Fluidez del cuerpo:** quieto, `dibujo_guardado()` lo conserva como imagen. Mientras una isla se abre o se guarda se arma
  en cada cuadro: solo pega imágenes, las sombras ya vienen dibujadas. `_ligera()` le quita puntos a la silueta, porque con
  música su borde se repasa en cada cuadro.
- **Vistas:** `niveles_lado()` empieza con las que eligió el usuario y, si no caben en la ventana, baja una vista a las demás;
  `ultima_vista` (la última que cambió) es la última en bajar. No toca `config`: en «Arriba» siguen como las eligió.
  `encoger_islas()` no achica nada en un costado, porque ahí ya se miden a su tamaño.
- **Selector:** `rect_vistas_lado()` (60 × 78) va al lado de la isla del mouse; `esquivar()` lo recorre si cae sobre otra cosa.
- **Despertar como cajón:** no escala. La pantalla parada mide `DESPIERTO_LADO` (240 × 348) y usa `lado_despierto{sufijo}.png`.
  `cajon()` dice cuántos píxeles salieron y `pintar_despierto_lado()` recorta lo que aún no sale. Las islas se van a la orilla.
- **Contenido parado:** `adentro(x0, y0, x1, y1)` es el `rect_en_pantalla()` de un costado: x de 0 a `DENTRO_ANCHO` (180). La
  barra de botones es la misma `BARRA`; `punto_barra()` la pone parada. `pintar_capa_pantalla(..., colgada=False)` la redondea
  también arriba, y los ambientes guardan sus adornos de la orilla cuando la pantalla es angosta (`_parada()`).
- **Junto a Brooh:** `junto_a_pastilla(ancho, alto)` pone la burbuja, los botones rápidos, el aviso del correo y la pista,
  con la flecha hacia él. Las rayitas de las islas guardadas (`rayitas_lado()`) y la cejita (22 × 52) van en la orilla.
- **Arrastrar:** en un costado se arrastra siempre, solo en vertical; al soltar se guarda `altura_lado`.
- Sin alitas de música.
- Pruebas: `prueba_costado.py`.

## Pantallas (`self.pantalla`)
| Valor | Qué muestra | Se llega desde |
|---|---|---|
| `inicio` | Los ojos grandes | Al despertar, o con ✕ |
| `pdf` | Convertir a PDF | Botón 📄, o soltando archivos |
| `correo` | Los correos importantes, o «Conecta tu Gmail» | Botón del sobre |
| `pronto` | Herramienta "Próximamente" | Botones bloqueados |
| `aviso` | Mensaje corto | Vista: Centrar o Tema |

**Clics:** `zonas()` devuelve `{nombre: rectángulo}` de lo que se ve; `zona_en()` busca cuál tocó el mouse
y `accion(zona)` hace lo que corresponde. En **modo depuración** todas las zonas se dibujan con su nombre.

## Comandos rápidos (`comandos.py`)
- **Agregar uno:** una fila en `COMANDOS` (clave, ícono, nombre, otras palabras). La clave es una zona de `Brooh.accion()`;
  con `di:` es una frase de `brooh_acciones.entender()`. Las herramientas de `INVENTARIO` entran solas. Sale en la cápsula y en Ajustes.
- **Vacía** (`llenar()` sin texto), las primeras filas son `FICHAS` (`fichas` dice cuántas): `como_va(clave)` dice el estado
  de cada herramienta o su frase de `EN_CORTO` (`utilidades.py`, la misma que la barra muestra al pasar el mouse).
  Después van hasta dos `sugerencias()` según el tipo de lo copiado (solo mira el formato) y el resto de `COMANDOS`.
  `caja(i)` dice dónde se ve cada fila; `saltar_renglon()` mueve las flechas como cuadrícula. El botón `todo` de `BARRA` la abre.
- **`Comandos`** se crea al usarla por primera vez. Su reloj solo corre mientras algo se mueve, y se cierra al perder el foco.
- **La tecla:** `Brooh.preparar_atajo_ia()` registra `AtajoGlobal`. Su `principal` dice si quedó Ctrl + Shift + Espacio u otro
  programa la tiene. Con `atajo_comandos` apagado, la tecla abre Brooh IA.
- Las órdenes corren en un hilo aparte; si fallan, `terminado` avisa en la pantalla de Brooh.

## Cuadros de preguntas (`cuadros.py`)
- **No uses `QMessageBox` ni `QInputDialog`.** Están `cuadro_texto()`, `cuadro_si_no()` y `cuadro_aviso()`; para algo especial,
  `Cuadro` con sus botones y los widgets que quieras (así se hacen el calendario y el de Gmail). El tamaño sale del contenido.
- **`padre`:** pasa siempre la ventana que pregunta. Las ventanas de Brooh van siempre arriba y, sin dueño, el cuadro puede quedar detrás.
- **`peligro=True`:** para borrar o cerrar algo. Empieza en Cancelar.
- **`dialogo_abierto`:** ponlo en `True` mientras el cuadro esté abierto, para que Brooh no se duerma. En Windows también sube
  los de elegir archivos, que son del sistema (`subir_cuadro`).
- **Sin caracteres raros en los textos:** si la letra no los tiene, Windows abre cientos de letras para buscarlos.

## Libreta (`libreta.py`, `hoja.py`, `ventana_libreta.py`)
- **Guardado:** las carpetas son el índice: `Documentos/Brooh/Libreta/<Materia>/<Tema>/<Título>.hoja` (JSON). La tarea y el PDF
  de entrega van junto a su hoja. `libreta.json` solo guarda colores. Una hoja dañada no se muestra ni se sobrescribe.
- **Rutas:** `nombre_de_archivo()` limpia los nombres, `ruta_libre()` evita pisar otro archivo y `Hoja.junto()` usa solo el nombre:
  un `.hoja` modificado no puede apuntar fuera de su carpeta. Borrar usa la papelera.
- **`adivinar()`:** compara las raíces (6 letras) del nombre y del texto de la tarea con los nombres de materias y temas y con lo
  que ya hay en ellos. No hay modelo ni entrenamiento: aprende porque la tarea corregida ya está en su lugar. Si dos materias
  empatan, pregunta. `leer_tarea()` corre en un hilo y lee como mucho 6 páginas.
- **`Mesa`** es un `QGraphicsView`: todo se mide en papel carta de 810 × 1050 y la vista escala, así la tinta no se mueve al estirar
  la ventana. Los renglones miden 30, múltiplo del alto: ninguno se parte entre páginas. La letra no depende del estilo.
  En una ventana grande la hoja no pasa de `ANCHO_COMODO` y queda centrada; `escalar()` es el único lugar que cambia el zoom.
- **Tinta:** `Trazo` guarda «x y grosor» en un solo texto. `viewportEvent` recibe el `QTabletEvent` con su presión; con mouse,
  `fuerza_del_mouse()` la imita con la velocidad. El marcador va debajo del texto.
  - `contorno()` convierte la raya en una sola forma rellena, que se calcula una vez. Mientras dibujas solo se repinta el
    pedacito nuevo: el costo no crece con lo larga que sea la raya.
  - `figura()` reconoce líneas, elipses, triángulos y cuadros. La llama `enderezar()` cuando la pluma lleva 480 ms quieta.
  - **Deshacer y rehacer** guardan listas de trazos (`atras`, `adelante`, hasta 60). Un `Trazo` guardado nunca se modifica: mover o
    pintar lo elegido con el lazo pone copias en su lugar (`cambiar_elegidos()`).
- **Útiles:** `Mesa.utiles` recuerda la tinta y el grosor de cada uno. La ventana solo pinta la barra y llama a `usar()`,
  `ajustar()` y `poner_formato()`; `movida` le avisa cuando algo de eso cambió.
- **Títulos y listas:** un título es el estilo `"t"` del pedazo de texto. Las listas y pendientes son letras normales al inicio del
  renglón (`VINETA`, `PENDIENTE`, `HECHO`), así las hojas viejas, la búsqueda y el PDF funcionan igual.
- **Tareas:** PDF (`QPdfDocument` desde memoria, para no bloquear el archivo) y fotos son páginas de fondo. Solo las 5 últimas
  páginas vistas conservan su imagen.
- **Tareas y Apuntes:** `Hoja.tipo` lee `datos["tipo"]`; sin él (hojas viejas), con `archivo`, `entrega` o `entregada` es tarea.
  No se mueve ningún archivo. `grupos()` arma «Por entregar» y «Entregadas» en Tareas, y los temas en Apuntes. Las pestañas
  usan `segmentos()` de la ventana base.
- **Barra:** `zonas_opciones()` arma las pestañas Texto (o el útil en uso), Insertar y Hoja; los botones se aprietan si no
  caben. Los estilos de letra son `"n"` negrita, `"s"` subrayado, `"c"` cursiva, `"x"` tachado y `"r"` resaltado.
- **Repasar:** `tarjetas_de()` toma cada renglón que termina en «?» con el siguiente como respuesta. `datos["repaso"]` guarda
  cuántas veces seguidas sabías cada pregunta; el repaso empieza por las de menos.
- **Temas:** `temas_de()` los toma de las hojas en memoria (se pide en cada cuadro). `chips()` los acomoda en renglones y
  `self.filtro` es el tema que se ve; `grupos()` lo ignora si ya no existe. `Letras.vacio` es el texto gris de un campo vacío.
- **Pegar:** `archivos_copiados()` lee los archivos del portapapeles; la `Mesa` los avisa con la señal `archivos`.
- **`hacer_pdf()`** dibuja la misma escena en un `QPdfWriter`, en un `.tmp` que reemplaza al anterior al terminar.

## Fluidez y música
- **Relojes:** los de animación usan `Qt.PreciseTimer`. En Windows el reloj normal va de 15.6 en 15.6 ms: uno de 12 ms
  saltaba entre 15 y 31 ms y se veían tirones. El preciso usa el temporizador multimedia (1 ms).
- **Bombo:** `actualizar_golpe()` toma `golpe` de `Oido.bajo` y, con cada bombo nuevo, pone `bombo = 1`, que se apaga en
  `paso_de_animacion`. `pintar_onda()` dibuja la onda y su eco en el borde del cuerpo, del trapecio, de cada isla y de las
  ventanas. Todo lo que ya usaba `golpe` (ojos, barra, botones, bicho) sigue ahora a los bajos. `pintar_ecualizador()`
  dibuja la bocinita (aro, cono que crece con `golpe` y ondita con `bombo`). El color de todo eso es `luz_musica()`:
  `COLOR_LUZ` de la apariencia, o `COLOR_TEXTO` en Relieve claro.
- **Islas por apariencia:** `_pintar_superficie(tipo="isla")` en `materiales.py` agrega un detalle fijo por material
  (laca: brillo arriba; relieve: ranura; tela: canto de aluminio; abismo: plancton; piedra: musgo con `hoja()`); Estándar lo
  pinta `pintar_fondo_isla`. `pintar_latido_isla` traza el borde con `luz_musica()` y alfa según `golpe`.
- **Baile:** `Oido.golpes` guarda la hora de cada bombo. `Oido.baile()` saca el tempo (promedio de la mitad central de
  los intervalos) y si el bombo cae parejo: `tranquila` (sin bombo o menos de 75 por minuto), `urbana` (75 a 105),
  `electronica` (118 o más y parejo) o `pop`. `Brooh.baile()` lo entrega (o `tranquila` sin oído) y
  `MiniBrooh.pose_baile()` lo vuelve salto, aplastado, volteo y vuelta usando `bombo` y `bombos_vistos`. Mientras
  baila en su casa no se va a pasear ni hace gestos al azar; si empieza la música mientras pasea, regresa por el camino
  más corto. `Brooh.baile()` solo cambia de estilo si el nuevo dura 3 s (`estilo_baile`). Si la salida de sonido
  cambia, `LectorBajos` vuelve a escuchar la nueva. `pintar_ceja()` (enrollado): un filo de `luz_musica()` cuyo brillo sigue a `golpe`, más la onda.

## Soltar archivos
- `dragEnterEvent` acepta solo archivos y muestra la pantalla `pdf` partida en dos (`Brooh.mitades()`: Libreta y PDF).
  `donde_soltar()` dice en cuál está, según `punto_arrastre` (que se actualiza al entrar, mover y soltar).
- En PDF van a `agregar_archivos()`. En Libreta, y todo lo que no sirve para PDF, a `VentanaLibreta.recibir()`.
- Siempre se usa `Qt.CopyAction`: con `MoveAction` la otra app podría borrar el original.

## Del celular (`celular.py`)
- **Servidor:** `Recibidor.encender()` abre un `ThreadingHTTPServer` (biblioteca estándar) en la IP de tu red local
  (`ip_de_tu_red()`, nunca `0.0.0.0`) y en un puerto libre. La dirección lleva un código de `secrets.token_urlsafe(16)`
  (128 bits) que se compara con `hmac.compare_digest`; sin él todo contesta 404.
- **Rutas:** `GET /<código>` da la página de subir (con `Content-Security-Policy` y `no-store`); `POST /<código>/subir`
  recibe el archivo crudo, con su nombre en el encabezado `X-Nombre`. No hay ruta para leer ni listar.
- **Límites:** 50 MB por archivo, 300 por encendido, 200 MB libres en disco, y 30 s sin datos cierran la conexión.
  `nombre_seguro()` quita carpetas, caracteres prohibidos y nombres reservados, y rechaza `EXTENSIONES_PROGRAMAS`.
  Se escribe en `.llegando-…` y se renombra al final con `os.replace`, así no quedan archivos a medias.
  `lugar_libre()` agrega (2), (3)… en lugar de pisar. Los nombres que son solo un código (iPhone) pasan a «Foto dd-mm HH.MM».
- **Pasos:** sin archivos, o con `ver_pasos` (zona `como`), `pintar_pasos()` ocupa la columna derecha en lugar de la lista.
- **Quitar:** la ✕ de cada fila (zona `quitar=i`, antes que `fila=i`) usa `QFile.moveToTrash`; si falla, el archivo se queda en la lista.
- **Señales:** `llego(ruta)` y `conectado()` cruzan del hilo del servidor a la ventana.
- **Rechazos:** al terminar, `finish()` sigue leyendo y descarta lo que el celular aún manda, hasta 10 segundos
  (`SEGUNDOS_AL_DESPEDIRSE`). Si se cierra con datos sin leer, el sistema corta la conexión y el celular pierde la respuesta.
  La página revisa el tamaño antes de mandar; el servidor lo vuelve a revisar.
- **Ventana:** `VentanaCelular` pinta el QR de `segno` píxel por píxel (sin suavizar, con su margen blanco) y la lista
  con miniaturas de `QImageReader`. Arrastrar una fila abre un `QDrag` con `CopyAction`. Un `QTimer` revisa cada 20 s y
  apaga el servidor tras 10 minutos sin uso; `closeEvent` lo apaga siempre.

## Agenda (`agenda.py`, `ventana_agenda.py`)
- **Por qué enlaces iCal:** la API de Teams (`EduAssignments`) pide permiso del administrador de cada universidad, y la de Classroom,
  verificación de Google. El enlace de calendario lo da cada plataforma al estudiante, sin contraseñas ni servidor propio.
- **Lectura:** `leer_ics()` entiende líneas partidas, texto escapado, zonas (IANA y nombres de Windows, con `QTimeZone`), alarmas y
  cancelados. Omite lo que se repite (`RRULE`) y se queda con 30 días atrás, 400 adelante y 1000 eventos como máximo.
- **Red:** solo `https`, también al redirigir (`SoloHttps`), 5 MB y 20 s. `webcal://` se cambia a `https://`.
- **Secretos:** cada enlace se cifra con `guardar_clave_segura` bajo su propio nombre. En el registro va solo el tipo de error.
- **Hilos:** `trabajar()` corre aparte y contesta con `llego`. `reloj_pc` llama a `paso()`, que revisa cada 30 minutos.
- **Juntar:** `juntar(hojas, eventos, hechos)` es la única lista de pendientes: la usan la ventana y los avisos. Una hoja recuerda su evento
  en `datos["agenda"]` y la fecha que traía en `datos["agenda_dia"]`; si la plataforma la cambia, manda la nueva.
- **Hojas en memoria:** si la Libreta está abierta, la Agenda usa sus mismas hojas, para que ninguna pise lo que guarda la otra.
- **Guías:** los pasos de cada plataforma están en `GUIAS`.

## Correo (`correo.py`)
- **Conexión:** `leer_correos()` entra a `imap.gmail.com` con `imaplib` (certificado verificado) y una contraseña de
  aplicación. OAuth pide que Google verifique la app para leer correos, por eso no se usa.
- **Solo lectura:** abre la bandeja con `EXAMINE` (`readonly=True`) y pide `BODY.PEEK` de `FROM` y `SUBJECT`.
- **Filtro:** usa la búsqueda de Gmail (`X-GM-RAW`) con las constantes `IMPORTANTES`, `DE_CLASES` (Classroom y Teams) y `SIN_LEER`. El spam vive en otra
  carpeta que no se abre.
- **Hilos:** `trabajar()` corre aparte y contesta con la señal `llego`. `turno` descarta lo que venía en camino si
  conectaste otra cuenta o te desconectaste. Si Google rechaza la clave guardada, `detenido` evita insistir.
- **Aviso:** `avisar()` crea `escena` cuando Brooh duerme y nadie lo estorba; si no, lo intenta cada 15 s.
  `pintar_aviso()` dibuja todo según los segundos que lleva. `rect_aviso()` entra en la máscara para recibir el clic.
- **Guía:** son las hojas `GUIA_CORREO` y «Si Gmail no conecta» de `PAGINAS_MANUAL`. `VentanaManual` pone ahí los botones de
  `BOTONES_GUIA`. La guía debe quedar en hoja izquierda (posición par).
- **En disco** solo quedan la cuenta, la clave cifrada y los números de los correos ya avisados o quitados.

## Memoria e hilos
- `Brooh.__init__` apaga la limpieza automática de Python (`gc.disable()`) y `reloj_memoria` llama a `gc.collect()` cada 30 s.
  Python limpia en el hilo que sea, y destruir un objeto de Qt fuera del hilo principal cierra el programa. No la vuelvas a
  encender ni llames a `gc.collect()` desde otro hilo.

## Brooh en persona (`actor.py`)
- `Actor` es una ventana transparente del tamaño justo de cada escena. Cada escena es un generador (`_entrar`, `_viajar`,
  `_despedirse`) y cada `yield` es un cuadro. Avanza según el tiempo real (`dt`, con tope): si la computadora se atora,
  sigue donde iba en lugar de brincar. Solo repinta el pedacito donde está.
- La maleta: `mudar_islas(guardar)` mete o saca las islas. La consola también viaja: al entrar sale primero (la ventana
  está con opacidad 0 hasta que llega) y al salir se guarda al final. `Brooh.foto_isla()` da una imagen de cada una; mientras vuela,
  su nombre está en `islas_fuera` y la ventana no la dibuja ni recibe clics ahí. `ISLAS` dice cómo se llama, se mide y se
  dibuja cada isla: una isla nueva se agrega en esa tabla. Pone primero las islas de la orilla y guarda primero las de
  junto, para que ninguna pase encima de otra. Al irse guarda al final la `"consola"`: `foto_isla()` la toma dormida o
  abierta, y la ventana queda con opacidad 0.
- `vuelan` = {isla: (su pedazo, cuánto va guardada)}. `pintar_dobleces()` la dobla en su lugar con el gesto de su material y `rastro()` la lleva
  a la maleta como una luz. Al llegar es lo mismo al revés.
- En un costado `puesto()` lo para a `PUESTO_LADO` píxeles de la orilla. Pone sus piezas de
  la más cercana a él a la más lejana, y al guardar al revés. `acomodo_lado()` no les da lugar a las que están en
  `islas_fuera`, así el cuerpo crece pieza por pieza sin mover las ya puestas; `lugar_isla()` usa `entero=True` para saber a
  dónde va cada una. `lado` vale −1 en la izquierda y dibuja a Brooh y su maleta en espejo.
- `mudarse()` es la escena de cambiar de lugar en Ajustes. Si lo cambias otra vez a medio camino, empieza de nuevo.
- `hecho_luz()` lo saca de sus ojos como una luz que toma forma, o lo regresa a ellos. `por_la_puerta(entra, tam)` lo trae o se lo lleva con su maleta
  por la puerta de su material. Con `se_va` activo, su lugar se duerme antes de que guarde sus islas. `saludar()` escribe letra por letra y toca su sonido al terminar.
- Al terminar de poner las islas, `_entrar` pide `Brooh.saludo_del_dia()` (título y detalle, una vez al día) y lo dice.
  El temporizador de 4.5 s de `Brooh` solo saluda si Brooh no está entrando (`actor.ocupado`).
- Si una escena falla a medio camino, `cuadro()` lo anota en `brooh.log` y `a_casa()` lo deja en su lugar, con ojos y con sus islas.
- `trato(config)` (`enfoque.py`) da cómo te llama: «señor Alan», «señora Alan» o «Alan», según `config["trato"]`.
- La pantallita y los puñitos se guardan en caché a
  la escala real de la pantalla (`devicePixelRatioF`), hasta 4×.
- La caja de diálogo está en `recorrido.py`: `letras_de()`, `medida_dialogo()` y `pintar_dialogo()`. La usan el recorrido,
  el saludo, la despedida y las burbujas de cada día.
- El saludo, la despedida y el recorrido los da Brooh (`Presentador`). Por las ventanillas viaja el personaje elegido
  (`pintar_mini`). `ocupado` dice cuál de los dos se dibuja.
- `Presentador` no salta de una pose a otra: `poner(pose)` cambia las metas (`POSES`) y `vivir(dt)` acerca cada parte
  con un resorte (`PARTES`: fuerza y freno). La pantallita y los puñitos usan el material del estilo
  (`pintar_superficie`), se dibujan una vez y se guardan en `_PIEZAS`.
- **Primera vez** (`recorrido_visto` en falso): `entrar(…, te_enseña=True)` termina el saludo sin ir a casa. Después
  `ir_a_enseñar(recorrido)` lo lleva a la escena, `Recorrido.recibir()` toma su lugar y al cerrarla regresa.
- **La pista** (`pista_despertar`): al terminar el recorrido se enciende, Brooh se queda abierto 6 s (`ms_mantener_abierto`)
  y lo dice en su burbuja. Dormido, `rect_pista()` / `pintar_pista()` ponen una flecha y `texto_pista()` (según enrollado y
  `abrir_al_pasar`) en un diálogo retro; la máscara la incluye. El primer despertar tuyo (`quiere_abrir`) la apaga y felicita.
- **Islas sueltas** (`islas_sueltas` en la configuración): `suelta(nombre)` dice si una isla se queda con Brooh enrollado.
  `pintar_islas(sueltas=False/True)` las pinta fuera del enrollado; `piezas_islas()` y `zona_en()` las incluyen en la máscara y los clics.
- **Charla:** `ms_charla` (6 a 12 min al azar) llama a `decir(frase_de_charla(hora, música))`; las frases están en `FRASES` (`enfoque.py`).
- **Recorrido retro** (`recorrido.py`): las medidas son de una escena de 300 × 220 que se dibuja agrandada y nítida. `u` es
  cuánto se agranda y siempre da píxeles enteros de la pantalla. La demo (`Demo`) va encima. `letras_de()` acomoda el texto en celdas y `escribir()` lo va mostrando.
- Para agregar un paso: una línea en `CAPITULOS` y, en `ayuda.py`, un método `demo_…` en `Demo`. El texto debe caber en
  tres renglones; lo revisa `prueba_mini_y_repisa.py`.
- Hay un solo Brooh. `fuera` dice si salió de casa y `con` a qué `MiniBrooh` fue. `MiniBrooh.revisar()` decide a quién le
  toca y llama a `ir_con(mini)`, o a `ir_con(None)` para volver a casa. Al llegar, `llegar_de_viaje()` le da el relevo.
- Sus ojos: `Brooh.animar_ojos()` mueve `ojos_k` (0 = anda fuera, 1 = en casa) y `ojos_titulo` (0 = en el centro, 1 = junto
  al título). `punto_ojos()` dice de dónde sale y a dónde regresa.
- Config `intro`: saludo y despedida. No salen al reiniciar por un estilo nuevo ni con algo en pantalla completa.
  `accion("salir")` espera a que termine, con un límite de 5 segundos.
- Los sonidos se preparan antes de empezar (`Sonidos.preparar`), para no trabar la animación. Las recetas se calculan con numpy: los de un estilo tardan unos 0.3 s, solo la primera vez.
- `mudar_islas()` toca `sacaN` cuando cada cosa sale de la maleta y `meteN` cuando cae en ella (`SONIDOS_MALETA`). La N sigue el orden, y a partir de la quinta se repite. Con No molestar callan.

## Mini Brooh (`mini_brooh.py`)
- `MiniBrooh(ventana, brooh)` sirve para cualquier ventana con `tarjeta()` o `margen()`; esa ventana no cambia.
- Solo se ve uno: `MiniBrooh.fila` guarda los que podrían verse, en el orden en que se abrieron, y `revisar()` muestra al
  primero. Al cerrar, minimizar o maximizar su ventana, le toca al siguiente.
- La ventana y su personaje se apuntan uno al otro. Por eso `Brooh.estrenar_ventana()` destruye la ventana anterior con
  `shiboken6.delete`: si lo hacía el recolector de Python, a veces cerraba Brooh de golpe.
- Camina sobre un `QPainterPath` con la forma del borde; `lugar` son los píxeles recorridos y el ángulo del camino
  lo gira. Estados: `casa`, `camina`, `pausa`, `cuelga`, `viaja` y `agarrado`. Colgado es un péndulo (resorte con freno).
- **Por toda la pantalla:** su ventana solo mide la anfitriona más `MARGEN`. Cuando lo agarras o se sale de ahí, `repintar()`
  crea un `Lienzo`: una ventana transparente del tamaño de la pantalla que no recibe clics (`WindowTransparentForInput`).
  Los dos dibujan con `pintar()` durante un par de cuadros, para que no parpadee, y al volver el lienzo se borra.
  `dentro()` evita que se salga de la pantalla. El reloj va a `MS_FLUIDO` en movimiento y a `MS_CUADRO` quieto.
- Se esconde si la ventana está maximizada, minimizada o cerrándose. Si el borde queda pegado a la orilla del
  monitor, camina un poco más adentro. Solo repinta el pedacito donde está (30 cuadros por segundo).
- `pintar_mini(p, personaje, colores, …)` dibuja a cualquiera de `PERSONAJES_MINI` (`utilidades.py`); la usan el que
  pasea y el selector de Ajustes (fila `personajes`). Está en `personajes.py`: una función por personaje (`DIBUJOS`)
  que pone rectángulos en una `Hoja` de 32 × 24 píxeles, donde un píxel es un cuadrito. La hoja se agranda sin suavizar y
  cada cuadrito mide píxeles enteros de la pantalla, así se ve nítido. `piel_de()` da el color de cada uno. `voltea` gira la cara y `vuelta` da
  el giro completo. Config `mini_personaje`; un valor desconocido dibuja a Brooh. Lo que se pone en cada estilo
  (`ESTILO_ACTUAL`) está en `VESTIR` y se dibuja sobre el personaje ya terminado.
  Para agregar uno: una línea en `PERSONAJES_MINI` y `HABILIDADES_MINI`, y una función en `DIBUJOS`.
- **Gestos:** `animar(dt)` elige uno de `GESTOS` cuando está parado, voltea la cara y resuelve el rebote (`aplasta`, un
  resorte). `aterrizar()` suelta las nubecitas. `tamano()` lee `mini_tamano` (`TAMANOS_MINI`).
- **Movimiento por personaje:** `ritmo()` da su velocidad al caminar y `habilidad()` elige entre colgarse
  (`SE_CUELGAN`) o `viajar()` a otro punto del borde. `viajar_un_paso()` calcula la ruta de cada uno con `k_viaje`
  (0 a 1). `linea()` da las puntas del hilo y `pintar_linea()` lo dibuja (luz, seda, chicle o cuerda).

## Estirar ventanas (`estirar.py`)
- Primero se pide `startSystemResize()` al sistema. En Mac no existe para ventanas sin marco: ahí `Estiron` cambia la
  geometría con el mouse y respeta el tamaño mínimo.
- `BordesParaEstirar(ventana, caja)` pone ocho orillas invisibles (`VentanaPintada` y el chat). `Ventanilla` detecta
  sus bordes por su cuenta y usa el mismo `empezar_a_estirar()`.
- `Ventanilla` se redibuja 1 de cada 4 pasos mientras Brooh va hacia ella, y guarda su sombra al terminar de crecer.
- Al abrirse, `VentanaPintada.mostrar()` toma su foto (`tomar_foto()`) antes de `show()`, que es cuando sale Brooh. Sigue en
  foto mientras `Actor.viaja_a(ventana)` y no la toques (`espera_a_brooh()`): dibujarla entera le quitaba cuadros al viaje.
  `guardar_de_una()` hace que `dibujo_guardado()` guarde las piezas desde esa primera vez. Lo que cambie el contenido al
  abrir va antes de `mostrar()`, como en `abrir_seccion()`.
- `VentanaPintada` dibuja siempre en sus medidas de siempre y escala todo con `escala_ventana()`; los clics se dividen
  entre esa escala. `tarjeta()` está en medidas de dibujo y `tarjeta_real()` en píxeles.
- **Ampliar:** `ampliar()` va a `lugar_amplio()` y regresa. Con `ZOOM_MAXIMO`, la escala no pasa de ese número y el resto es
  espacio para trabajar (Libreta); sin él, la ventana crece sin deformarse. Deja libre la franja de arriba, donde vive Brooh.
  - `volar()` toma una foto de antes y otra de después, y anima solo las fotos: no importa cuánto tenga la ventana. La de antes
    se desvanece al principio, porque estirar dos fotos grandes en cada cuadro cuesta el triple que una. Mientras,
    la ventana cubre los dos lugares y `medida()` dice el tamaño final, que es con el que se acomoda todo.
  - Los widgets hijos se acomodan y se esconden en `repartir()`. Una subclase con widgets debe definirlo.
- El tamaño se guarda en `tamanos_ventanas` (`config.py`: `tamano_guardado()` y `guardar_tamano()`).
- `animando()` dice si hay algo moviéndose: si no, la ventana se redibuja una de cada cuatro veces.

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
| Dormido | El aparato de su estilo, arriba | `Brooh` (apertura ≈ 0) |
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

## Lector de música (sección 9)
- Música: `LectorMusica(QThread)` corre un bucle `asyncio` que pregunta al control de medios de Windows
  (`GlobalSystemMediaTransportControlsSessionManager`) cada segundo y manda un `dict` con la señal `cambio`.
  Las órdenes ⏮ ⏯ ⏭ van por una `queue.Queue`. `posicion_musica()` calcula el avance entre lecturas.
- La alarma elegida en versiones anteriores se sigue leyendo de `QSettings("Brooh", "Pomodoro")`.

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
- **Variantes** (`VARIANTES`): un tema completo por estilo (`original`, el predeterminado, `estandar`, `relieve`, `analogico`, `abismo`,
  `ruinas`). Cada una guarda:
  - `colores`: los que cambian sobre `TEMAS[claro|oscuro]`;
  - `ventanas` y `texto`: el fondo y el texto de Ajustes, el Manual y la bienvenida;
  - `papel`: las hojas del Manual;
  - `cuerpo`: el cuerpo de Brooh en Brooh IA;
  - `ambiente`: el lugar donde vive, una clave de `AMBIENTES` (`cocina`, `cristal`, `taller`, `radio`, `caverna` o `selva`);
  - `sufijo`: el de sus imágenes y su ícono;
  - `material`: `laca` (Original), `vidrio` (Estándar), `relieve`, `tela`, `abismo` o `piedra` (ver `materiales.py`);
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
  la variante: `frames/despierto_base{sufijo}.png` y `lado_despierto{sufijo}.png`. Si falta alguna, usa la de Estándar.
- `pintar_ambiente()` (`dibujos.py`) dibuja el lugar de cada estilo con su función de `AMBIENTES`, detrás del texto:
  - lo llaman `pintar_vidrio()` (Brooh despierto, ventanilla, isla de enfoque) y `VentanaPintada.paintEvent()`;
  - cada partícula sale de `_azar_fijo(i)` y del tiempo, sin guardar listas;
  - `pintar_senal()` pinta lo que acompaña al mouse en cada apariencia (tabla `SENALES`, una función por ambiente). Va encima de la
    pantalla despierta, salvo las de `SENALES_DETRAS` (Estándar y Relieve), que son del fondo y `fuerza_senal()` atenúa donde hay texto; siempre en el lugar exacto del mouse (`raton(..., exacto=True)`). `_RATON` guarda además su velocidad (`vel`), cuánto
    ha recorrido (`giro`) y por dónde pasó en los últimos `ESTELA` segundos (`pasos`).
    `mouseMoveEvent` la redibuja al instante, sin esperar al reloj, y como mucho cada 6 ms.
  - `raton(pintor, rect)` les dice dónde está el mouse y cuánto caso hacerle (0 a 1): lo sigue con retraso y se olvida de él
    a los 1.5 s quieto. Se calcula una vez por cuadro para todas las ventanas.
- **Cambiar de estilo reinicia Brooh.** `aplicar_ajuste("estilo" | "tono")` guarda y llama a
  `cambiar_estilo_reiniciando()`:
  0. si `ocupado_para_reiniciar()` devuelve algo (sesión de enfoque viva, pantalla `enfoque_fin` o `respirar`, o
     `Ventanilla.trabajando()`), solo avisa con `decir()` y crea `reloj_estilo_pendiente` (QTimer de 2 s) que vuelve a
     llamar a la función hasta que esté libre; si el estilo guardado ya es `VARIANTE_ACTUAL`, cancela la espera;
  1. avisa al usuario;
  2. llama a `actualizar_iconos_de_accesos()`;
  3. a los 900 ms, `reiniciar_brooh([ARGUMENTO_APARIENCIA])`.

  Con `--abrir-apariencia`, `main.py` no muestra la intro y abre `abrir_apariencia()`. `reiniciar_brooh()` no
  pasa al proceso nuevo `--abrir-apariencia` ni `--al-iniciar-windows`, y le agrega `--reinicio`.
- **Íconos:**
  - `main.py` llama a `QApplication.setWindowIcon(icono_del_estilo())`; la bandeja y la ventanilla lo usan también.
  - En Windows, `actualizar_iconos_de_accesos()` (`sistema.py`), también desde `probar.bat`:
    1. copia `frames/iconos/brooh{sufijo}.ico` a `~/.brooh/iconos/`;
    2. cambia `IconLocation` de los `Brooh.lnk` del Escritorio y de Inicio que apuntan a un `Brooh.exe`
       (Estándar: el ícono del propio `.exe`);
    3. al terminar, `SHChangeNotify(SHCNE_ASSOCCHANGED)` para que el Explorador redibuje el ícono.

    No hace nada si `en_tu_carpeta_de_usuario()` es falso (las pruebas usan una carpeta de mentira).
    En Mac no toca `Brooh.app`: ponerle un ícono rompe el sello de su firma y macOS olvida los permisos.
    Usa PowerShell en segundo plano y pasa las rutas en variables de entorno. Corre al arrancar, porque
    `actualizarBrooh.bat` recrea los accesos con el ícono del `.exe`, y al elegir el estilo.
- `config.py` (versión 5) migra `estilo: formal` → `relieve` y `pastel` → `estandar`.

## Materiales (`materiales.py`)
Pinta las piezas con el material del estilo. Cada función devuelve `None` o `False` en Estándar (`vidrio`), y
quien la llama dibuja lo de siempre; así Estándar no cambia, salvo por
su luz de abajo.
- `pintar_superficie(pintor, rect, radio, tipo)`: el cuerpo de una ventana, isla, tarjeta o barra
  (relieve con sombras, tela: grafito con canto de aluminio y la barra de cuero, abismo con filo de plata y adornos en las esquinas,
  piedra con grano, remaches, filo de oro y musgo). Devuelve la forma.
- `pintar_capa_pantalla(...)`: el acabado de la pantalla de Brooh, la ventanilla y la isla de enfoque (en lugar de
  `pintar_vidrio`).
- `pintar_boton_material(...)`: botones normales, principales y redondos (en Abismo, rombos); devuelve el color
  del texto.
- `pintar_interruptor_material`, `pintar_pozo` + `pintar_opcion_elegida` (selector de segmentos),
  `pintar_eleccion_menu`, `pintar_fila_material` y `pintar_separador_material`.
- `radio_isla(rect)`: compactas son una pastilla; extendidas, una tarjeta con `RADIO_ISLA`.
- `luz_de_abajo(pintor, rect, radio, fuerza, color)`: la luz de la orilla de abajo de Brooh, sus islas y su pantalla. Cada
  material tiene la suya en `LUCES` (`_luz_tira`, `_luz_vidrio`, `_luz_ranura`, `_luz_dial`, `_luz_plancton`,
  `_luz_grieta`). `fuerza` sube con la música y se redondea de 0.04 en 0.04: cada nivel se dibuja una vez y se pega con
  `dibujo_guardado`. `pintar_dormido_lado()` dice dónde queda la orilla de cada aparato.
- Tablas: `RADIO_VENTANA`, `RADIO_ISLA` y `RADIO_BOTON_MATERIAL` (qué tan redondas son las esquinas).
- Brooh IA: `colores_ia()` le pasa `material` y `letras`; `_hoja_del_material()` (`brooh_ia.py`) ajusta las
  esquinas, el botón principal (naranja, oro, plata o blanco) y las letras de títulos y números.

### La luz de las islas

`luces.py` mueve una luz en la orilla de abajo de cada isla con `pintar_luz_viva(pintor, rect, radio, tiempo, golpe)`, que llaman
`pintar_fondo_isla()` y, en un costado, `piezas_lado.py`. La orilla encendida que no se mueve ya viene en las piezas de `Frames/`.

- Hay una función por material en `VIDAS`. Usan `_mancha()`, una mancha de luz guardada como imagen, así que pegarla cuesta casi nada.
- El tiempo de cada isla se atrasa según su lugar, y por eso la luz parece pasar de una a otra.
- `largo_de_luz()`, `celdas_ranura()` y `puntos_grieta()` (en `materiales.py`) dan la geometría que comparte con `luz_de_abajo()`.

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
- **Tamaño de las islas:** `ESCALA_ISLAS` (`ajustes.py`). Todo se mide en grande; `encoger_islas()` encoge al pintor y
  `@a_escala_de_islas` da al mouse y a la máscara el lugar real. Una función nueva que mida islas lleva ese decorador.
- `pintar_fondo_isla()` (`arriba.py`) dibuja su cuerpo. Los contenidos compacto y extendido se cruzan
  con opacidad durante la animación.
- **Música:** `LectorMusica` filtra por app (`APPS_DE_MUSICA`, `es_app_de_musica`); `VolumenMusica` usa pycaw
  (volumen y medidor de sonido por app) para el volumen y el ritmo (`actualizar_golpe`). `color_de_portada()` elige el color.
- **Crédito del clima:** `pintar_credito_clima()` y la zona `hoy_credito`, junto a los datos, como pide la licencia de Open-Meteo.
- **Hoy:** `LectorClima(QThread)` → Open-Meteo (geocoding + forecast) cada `CLIMA_CADA_MINUTOS`; `tipo_de_clima()` traduce
  el código WMO; `pintar_clima()` dibuja los iconos.
- **Rendimiento:** `LectorRendimiento(QThread)`: psutil (CPU, RAM, disco, red) y contadores PDH de Windows para la GPU
  (`\GPU Engine(*)\Utilization Percentage`, motores 3D). `pintar_icono_hw()` dibuja los iconos.
- **Modo juego:** `LectorFPS(QThread)` detecta un juego en pantalla completa (`juego_en_pantalla()`), corre PresentMon
  (`--output_stdout`) solo mientras hay juego y calcula FPS con `MsBetweenPresents`. `BarraJuego(QWidget)` es una ventana
  aparte, siempre encima y transparente a los clics, con las letras y colores del estilo. `DescargaPresentMon`, `tengo_permiso_fps()`, `pedir_permiso_fps()`
  (grupo S-1-5-32-559) resuelven lo necesario. `nunca_activar()` le pone `WS_EX_NOACTIVATE`: un juego en pantalla completa
  se minimiza si otra ventana le quita el primer plano. `Partida` junta los FPS (sin los 5 s de carga) y `resumen()` da el
  promedio y el 5 % más bajo; `BarraJuego.seguir_partida()` la sigue y `terminar_partida()` la dice 20 s después de dejar
  el juego. `pantalla_exclusiva()` (`SHQueryUserNotificationState` = 3) marca si fue exclusiva: entonces avisa una vez por
  juego (`config["fps_avisados"]`) que use Sin bordes.
- **Botones rápidos:** `RAPIDOS`, `zonas_rapidos()`, `pintar_rapidos()` (salen con `rapidos` 0→1 al acercar el mouse).
  Enrollado: `config["enrollado"]` + `enrollado_k` (ver «Salidas y regresos») y `pintar_ceja()` con los ojos;
  la máscara queda en `rect_ceja()`. `islas_guardadas` fuerza las rayitas; `no_molestar` = despertar con clic + sin avisos.
- **Música:** `LectorMusica.ordenes` acepta `("posicion", segundos)` → `try_change_playback_position_async` (ticks de 100 ns).
  `abrir_app_de_musica()`: `spotify:` / `shell:AppsFolder\\<AUMID>` / traer su ventana al frente. Zonas `mus_progreso`, `mus_app*`.
- **Resortes:** `resorte(valor, velocidad, meta)` (sección 2) da el rebote de `guardado`; las islas guardadas
  se escalan en vertical desde arriba (`plegado(orden)`, `enrollar_isla()`), en cascada, en vez de encogerse de lado.
- **Islas discretas:** `ventana_ocupa_zona(zona_islas)` (cada ~0.5 s, borde real con DWM) → `islas_guardadas()` según
  `islas_arriba` (`discretas` / `siempre` / `escondidas`). `islas_vista: al_acercar` (o el botón rápido
  `islas_guardadas`) las trata como discretas aunque no haya ventanas arriba. En discretas el mouse en la orilla de arriba las revela
  (`revelar_hasta`). Guardadas = visibilidad 0 + `rayitas` 0→1 (`rects_rayitas`, `pintar_rayitas`), que entran en la máscara.
- **Pantalla completa:** `ventana_en_pantalla_completa()` (cada ~0.5 s) → `oculto` 0→1 con `setWindowOpacity`; la máscara
  queda en 1 px y no se dibuja. `saliendo` (primera conexión a `aboutToQuit`) evita encender lectores al cerrar.
- Configuración: `musica`, `estilo_musica`, `hoy`, `ciudad_clima`, `rendimiento`, `modo_juego`; `version_config` permite
  migrar configuraciones viejas en `cargar_config()`.

## Captura inteligente (secciones 7 y 9)
- `iniciar_recorte()` esconde a Brooh y `tomar_foto()` (`screen.grabWindow(0)`) abre `RecorteDePantalla(QWidget)`:
  selección, barra de acciones y mensajes. `LectorTexto(QThread)` usa `Windows.Media.Ocr` (`modulos_ocr()`, winrt) sobre
  un PNG (se agranda ×2 si es chico). Portapapeles con memoria: `QClipboard.dataChanged` → `al_copiar()` → `self.copiados`.

## Brooh IA (`brooh_ia.py`)
`ventana_brooh.py` solo usa una clase: `BroohIA(colores, fuente, al_cambiar_atajo, preparar_ventana, herramientas, en_su_lugar)`.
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
| 1. Datos y ajustes | `~/.brooh/ia/ajustes.json`: `activada` (`None` = aún no se preguntó), `modo` (`auto`/`local`/`nube`), `modo_investigar`, `permiso_acciones` (`siempre`/`cambios`/`nunca`), `bienvenida_vista`, `modelo_local`, `modelo_nube`, `clave_guardada`, `preguntar_nube`, `acciones`, `voz_habla` (`siempre`/`cuando_hablo`/`nunca`), `voz_tipo`, `voz_sistema`, `voz_velocidad`, `ventana_chat` (posición y tamaño) y `fijar_encima`. `guardar_json()` usa `escribir_json()` de `config.py` (en Mac/Linux, además, con permisos `600`). `cargar_ajustes()` detecta la clave en texto plano de la versión anterior para cifrarla. |
| 2. Clave con candado | `guardar_clave_segura()` / `leer_clave_segura()`. En Windows usa DPAPI (`CryptProtectData` con `ctypes`; se guarda `"dpapi:" + base64`). En Mac usa el Llavero (`security add/find/delete-generic-password`, servicio «Brooh IA»; se guarda `"llavero"`; la clave entra por `security -i`, no como argumento, y se comprueba leyéndola). Si no hay dónde cifrarla, la clave solo vive en memoria. |
| 3. Memoria | `Memoria`: `conversaciones.json` (hasta 100, de 300 mensajes cada una; cada mensaje guarda `rol`, `texto`, `cerebro`, `modelo`, `hora`, `mostrar` y `nota`), `perfil.json` (`nombre`, `estilo`, `idioma`, `sobre_mi`), `recuerdos.json` y `documentos/` (el texto de cada archivo + `lista.json`). `leer_documento()` lee PDF (pypdf), `.docx` (el XML del zip) y texto. `exportar()` y `borrar_todo()`. `instrucciones(memoria, cerebro)` arma el mensaje de sistema con el perfil, los recuerdos y los documentos (6.000 letras para la PC, 300.000 para la nube), y, en **Mi PC**, le explica que use sus herramientas cuando le piden hacer algo en la PC (el chat lo muestra como botón; nunca se hace solo); en **Investigar**, que no toca la PC. `mensajes_para_cerebro(sistema, mensajes, cerebro)` elige la parte de la conversación que cabe (ver «Cómo piensa el cerebro»). `leer_documento_con_ruta()` + `guardar_documento()` leen los archivos en un hilo. |
| 4. Tu PC y cerebros | `revisar_pc()`: RAM, RAM libre, disco libre (carpeta de `OLLAMA_MODELS` o el usuario) y tarjeta gráfica (Windows: registro `{4d36e968…}` → `DriverDesc` y `HardwareInformation.qwMemorySize`; Mac: `sysctl`, chip M = memoria compartida). `CEREBROS` lista cada modelo con su descarga, `ram_min`, `ram_ideal`, `vram_ideal` y, si sabe pensar antes de responder, `piensa`. `que_tal_va()` devuelve `bien`/`justa`/`no`; `recomendar()` y `mas_pequeno_que()` eligen el modelo. También hay funciones para Ollama (`modelos_ollama`, `abrir_ollama`, `mantener_modelo`, `borrar_modelo`) y para Gemini (`modelo_nube`, que busca el `gemini-X-flash-lite` más nuevo (los «flash» normales tardan de 15 a 45 s con la clave gratis), y `probar_clave`). |
| 5. Enrutador | `elegir_cerebro(modo, local_listo, hay_clave, texto, letras_documentos)`. Lo privado (`es_privado`: palabras como contraseña o tarjeta, correos, números largos) va a tu PC. `preguntar()` revisa también los documentos: si uno parece privado e iría a la nube, el motivo es `documento_privado` y siempre pide permiso (`SIEMPRE_PREGUNTAR`); los aceptados quedan en `documentos_permitidos`. Lo difícil (`es_dificil`: más de 1.500 letras, documentos largos o palabras como «analiza» o «programa») va a la nube si hay clave. Si no, responde tu PC. |
| 6. Hilos | `Tarea` (corre una función y emite `listo`), `HiloRespuesta` (streaming de Ollama o Gemini con `http.client`; señales `trozo`, `terminado` con las palabras por segundo, `fallo` con un tipo de `ERRORES` y `despertando`; `detener()` corta la conexión en cualquier fase; `cortada` indica que llegó a `LARGO_MAXIMO`), `HiloDescarga` (`/api/pull`). `TraductorImagen`: traduce las líneas de una captura sin abrir el chat, por partes. Elige el cerebro: tu PC; la nube solo si ya la aceptaste y `es_privado()` dice que no. Si no hay cerebro, emite `fallo("sin_cerebro")` (o `"apagada"`). Pide una lista JSON, que lee `leer_traducciones()` (acepta también «1. …»). Las reglas y los arreglos vienen de `traduccion.py`. |
| 7. Núcleo | `NucleoIA(QObject)`: estado compartido y señales `cambio`, `avance`, `avance_voz` y `activacion`. Crea la `Voz` y el `Oido` solo cuando se usan (`voz`, `oido`) y descarga la voz natural o el oído (`descargar_voz`). Guarda los hilos vivos (`lanzar` / `_soltar_hilo`), vigila a Ollama cada 3 s mientras lo instalas, carga el modelo con la primera pregunta (`keep_alive` 2 min, `MANTENER_CARGADO`), lo libera (`keep_alive` 0, solo si `modelo_cargado()` lo ve en `/api/ps`; si no, pedirlo lo cargaría) y avisa si la memoria libre o la velocidad no alcanzan. |
| 8. Estilo y piezas | `calcular_paleta()` (a partir de los colores de Brooh) y `hoja_de_estilo()`, sin emojis. `pintar_brooh(pintor, rect, estado, t, mirar, apertura, nivel)` dibuja a Brooh en 8 estados (`normal`, `escuchando`, `pensando`, `hablando`, `feliz`, `error`, `curioso`, `dormido`); `cara_brooh()` e `icono_brooh()` lo guardan como imagen. `AvatarBrooh` lo anima (parpadeo, mirada que sigue al cursor; su reloj solo corre mientras se ve). `pintar_icono` dibuja los íconos de línea de los botones (`IconoBoton`). También: `Puntos` (pensando), `OndaVoz` (nivel del micrófono), `aparecer()` y `menu_bonito()`. |
| 9. Paneles | `PanelCerebro` (tu PC, tabla de requisitos, pasos de Ollama y descarga), `PanelNube` (guía para la clave), `PanelVoz` (con quién hablas, con dos `TarjetaQuien`; cuándo habla, velocidad, voz del sistema y descargas de voz y oído con `FilaDescargaVoz`), `PanelTuPC` (RAM, disco, programas y limpieza; todo lo que borra o cierra pregunta), `PanelPrivacidad` (modo, preguntar antes de la nube, acciones en tu PC, desactivar) y `PanelSobreTi` («Lo que sé de ti», con pestañas). |
| 10. Asistente y Centro | `Asistente`: 4 pasos (bienvenida, `PanelCerebro`, `PanelHabla`, `PanelNube`); «No, gracias» llama a `activar(False)` y no hace nada más. Sin cerebro o sin voz, el botón dice «Más tarde». `CentroIA`: los ajustes en una ventana aparte (queda de respaldo); `ir_a(seccion)` acepta la clave (`cerebro`, `nube`, `voz`, `pc`, `privacidad`, `sobre_ti`). `AjustesIA`: los mismos paneles **dentro del chat**; con menos de 760 px las secciones pasan de la columna a una fila que se desliza (`acomodar()`), y los paneles se deslizan a lo ancho si no caben. |
| 11. Chat | `ChatIA`: ventana propia sin bordes (se arrastra por la `Cabecera`, `BordesParaEstirar` para el tamaño, alfiler para fijarla encima). Botones de ventana: `showMinimized`, `alternar_maximizar()` y `esconder()`; `changeEvent` quita el margen de la sombra al maximizar (`margen()`) y cambia el ícono. `vistas` (pila): 0 = la conversación, 1 = `AjustesIA` (se crea la primera vez); `mostrar_ajustes(seccion)` / `mostrar_chat()`, y `BroohIA.abrir_ajustes()` abre ahí. `acomodar_chat()` (en cada `resizeEvent`): con menos de 600 px «Recientes» se turna con la conversación (`cajon_abierto`), la cabecera esconde sus letras y el alfiler y `PildoraCerebro.compactar()` deja solo el punto; con menos de 430 px las sugerencias van en una columna. Arriba: `AvatarBrooh`, nombre, estado, `PildoraCerebro`, Ajustes y el menú ⋯. En medio, una pila: la pantalla de inicio (saludo y `SUGERENCIAS`) o la conversación (`MensajeBrooh`, `MensajeTu`, `TarjetaAccion`, `TarjetaMemoria`, `TarjetaDescargaVoz`). Abajo: avisos, acciones rápidas y `CampoChat` (crece hasta 5 líneas) con adjuntar, micrófono y enviar. `enviar_texto()` prueba primero `brooh_acciones.entender()`: si es una acción la hace al instante (o pide permiso), si no, pregunta al cerebro. Si la nube falla, muestra el error y **Reintentar**; nunca repite la pregunta con tu PC por su cuenta. Con Gemini 3 o más nuevo, `desde_nube()` pide `thinkingLevel` («medium» en los lite, «low» en los demás) para que la primera palabra llegue antes de `ESPERA_NUBE`. `elegir_cerebro()` en modo `auto` (Investigar) manda a la nube todo lo que no sea privado (motivo `investigar`). Si el modelo guardado no es lite, usa `MODELO_NUBE_RESPALDO` (`gemini-flash-lite-latest`). `modelo_nube()` devuelve `(lite, flash)` y se guardan en `modelo_nube` y `modelo_potente`. Con motivo `dificil`, `HiloRespuesta.potente` = el flash: `desde_nube()` lo intenta con `ESPERA_POTENTE` (20 s) y, si falla antes de escribir, responde el lite (`respaldo` = True; la burbuja lo dice). Si detienes una respuesta sin texto, `al_terminar()` pone «Lo detuviste.». `reloj_liberar` suelta el modelo 30 s después de ocultarse. Si el cerebro no estaba cargado, `al_despertar()` muestra «Despertando mi cerebro…» al instante; si la respuesta tarda más de 2.5 s en empezar, `avisar_espera()` muestra «Pensando…» (o «Esperando a la nube…»). Si no hay `modelo_nube` guardado, usa `MODELO_NUBE_RESPALDO` y `NucleoIA.buscar_modelo_nube()` busca el más nuevo en un hilo. `Voz` y `Oido` guardan sus hilos en `hilos` hasta que terminan (un `QThread` borrado mientras corre tumba el programa); `HiloHabla` se puede parar con `cancelado`. |
| 12. Atajos | `AtajoGlobal(al_presionar, al_hablar)`: comandos (Ctrl + Shift + Espacio) y hablar (Ctrl + Alt + Espacio; en Mac, Option + Shift + Espacio). En Windows: `RegisterHotKey` y `WM_HOTKEY` en `nativeEventFilter`. En Mac: Carbon `RegisterEventHotKey` + `InstallEventHandler` y el id de cada atajo con `GetEventParameter` (con `ctypes`; sin permisos de accesibilidad). |
| 13. BroohIA | La puerta para `ventana_brooh.py`: `abrir(texto, escuchar)`, `hablar`, `abrir_asistente`, `abrir_ajustes(seccion)`, `aplicar_colores`, `usar_herramienta` y `cerrar`. |

### Buscar en internet (`internet.py`)
- `hace_falta(pregunta, cerebro)`: busca **antes** de responder si la pregunta es de hoy (`ACTUAL`), pide buscar
  (`PEDIDA`) o, con el cerebro de tu PC, pide un dato exacto (`DATO`). Nunca si habla de ti (`TUYO`) o es muy larga.
- **Después**, `HiloRespuesta` busca si el cerebro pidió `[[BUSCAR: palabras]]` (`PATRON_BUSCAR`) o si `no_supo()`, y
  responde otra vez con lo encontrado. La señal `investigando` muestra «Buscando en internet».
- `buscar()` pregunta a la vez, en hilos, a `_cambio` (open.er-api.com), `_noticias` (RSS de Google Noticias) y `_wikipedia`
  (búsqueda en español; de la primera página, los párrafos que tocan la pregunta y, si dice poco, su principio en inglés,
  en `_mas_de`, que si falla deja lo que ya había). `_bajar` espera una vez si el sitio pide calma (429).
- `para_el_cerebro()` recorta lo encontrado (2.800 letras para tu PC, 12.000 para la nube) con la orden de no inventar datos;
  `fuentes()` arma los enlaces que `MensajeBrooh.poner_fuentes()` muestra y la memoria guarda en `fuentes`.
- `NucleoIA.puede_buscar()`: falso con `modo` `local` o con `internet` apagado. `ChatIA` tampoco busca con texto privado,
  texto copiado, documentos adjuntos o cuando eliges el cerebro. Sin cerebro, `responder_sin_cerebro()` enseña lo encontrado.
- **Pensar:** con un cerebro que tiene `piensa` y una pregunta de cuentas o lógica (`es_de_razonar`), `desde_ollama()`
  manda `think: true` y `PARA_PENSAR` tokens de más. Si se le acaba el espacio pensando y no escribió nada, contesta otra vez
  sin pensar. Con los demás manda `think: false` (los cerebros nuevos piensan solos si no se les dice).
- `formulas_legibles()` pasa el LaTeX a texto (`\frac{V}{R}` → `V / R`) fuera de los bloques de código.

### Cómo piensa el cerebro y tiempos límite
- **Opciones de Ollama** (`OPCIONES_LOCAL`, se mandan siempre para que no dependan de la versión de Ollama):
  `num_ctx` = `MEMORIA_DE_TRABAJO` (4096), `num_predict` = `LARGO_MAXIMO` (1024) y `temperature` 0.5. La nube usa
  `generationConfig` con `temperature` 0.5. Al despertar el cerebro y en `mantener_modelo()` también se manda
  `num_ctx`, porque con otro valor Ollama lo cargaría dos veces.
- **Historial con presupuesto** (`mensajes_para_cerebro`): el cupo es `MEMORIA_DE_TRABAJO − RESERVA_RESPUESTA (800)
  − instrucciones`, contado con `tokens_aprox()` (`LETRAS_POR_TOKEN` = 3, una cuenta de más a propósito). Entra
  siempre el último mensaje (si no cabe, solo su principio, y el chat lo avisa); luego los anteriores, del más nuevo
  al más viejo, hasta `MENSAJES_AL_CEREBRO` (12). De lo que no cupo, las últimas 6 preguntas se agregan como resumen
  a las instrucciones. La nube recibe los últimos `MENSAJES_A_LA_NUBE` (30), sin las preguntas privadas que respondió
  tu PC (`sin_privados()`). `reintentar()` repite con el mismo cerebro.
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
  `cambiar_volumen` mueve el volumen general con pycaw y `controlar_lo_que_suena` usa `medios.controlar`, que recorre todas las sesiones de medios de Windows.
  `_pausadas` recuerda lo que pausó Brooh y «sigue» se lo devuelve aunque otra sesión diga que suena: Spotify a veces lo dice estando callado.
  Si ninguna contesta, quedan las teclas multimedia (`tecla_musica`; Mac: AppleScript a la app que está sonando, `_app_de_musica_mac`).
- `estado_pc()` agrupa los procesos por programa (`psutil`); `cerrar_programa` pide cerrar sin forzar. `hacer()` nunca devuelve el texto de «Listo» si la acción falló. Windows no deja cerrar desde otro
  programa los que corren con permisos de administrador, como el Administrador de tareas: ahí avisa.
- `como_va_tu_pc()`: memoria y los cuatro programas que más usan, en una línea para el cerebro local. `HiloRespuesta` la pide en su hilo (tarda más de un segundo) solo si la
  pregunta habla de tu computadora (`HABLA_DE_TU_PC`).
  `medir_limpieza()`, `borrar_temporales()` (más de 24 h), `vaciar_papelera()` y `borrar_archivos_de_brooh()`.
- Regla: lo sencillo, también cerrar lo que pediste con claridad, se hace al instante. `permiso=True` marca lo que pregunta antes: apagar, borrar, quitar del inicio, un juego, una terminal
  (`CORTA_LO_QUE_HACE`) y un nombre que solo se parece (`PARECIDO_DUDA`). `hay_que_preguntar()` (`brooh_ia.py`) decide con eso, el modo elegido y si lo propuso el cerebro.
- `_de_cerrar()` separa tres casos: terminar el enfoque (`fin_enfoque`), cerrar algo de Brooh (`cerrar_mio` → `Brooh.cerrar_lo_mio()`) y cerrar una app, una pestaña, un juego o lo del
  frente (`cerrar`). «Quita» solo cierra si reconoce el nombre. Pruebas: `prueba_cerrar.py`.
- Tipos nuevos: `doctor`, `cerrar` (`procesos_de(nombre)` busca los procesos con `programas_abiertos()`, que nunca da los de `SISTEMA`; en Mac da el
  nombre de la app que contiene al proceso, y lo que no vive en una app es de macOS), `inicio`,
  `brillo` (`cambiar_brillo`, WMI por PowerShell; solo pantallas de laptop), `tema` (`poner_modo_oscuro`: registro
  `Personalize` en Windows, AppleScript en Mac) y `ajustes` (`abrir_ajustes`: solo las secciones de
  `AJUSTES_DEL_SISTEMA`, como `ms-settings:` o `x-apple.systempreferences:`; nunca una dirección escrita por alguien).
- `programas_de_inicio()` lee `HKCU\…\Run` y su estado en `StartupApproved\Run` (par = activo, impar = desactivado).
  `quitar_del_inicio(clave)` escribe `03` ahí, igual que el Administrador de tareas. Solo se ofrecen los de
  `SE_PUEDEN_QUITAR` (lanzadores de juegos, chat, música, nube, navegadores); los del sistema y drivers no se tocan.
- `doctor_pc()` → `{"pc", "hallazgos"}`: procesador (dos medidas de `cpu_percent` a 1 s), memoria (si pasa del 75 %),
  inicio, disco (menos del 15 % libre) y días sin reiniciar. Cada hallazgo trae `titulo`, `porque`, `grave` y
  `accion`. `TarjetaDoctor` y `FilaDoctor` lo muestran; el botón de cada fila es el permiso de esa sola acción.

- Avisos de la PC (`ventana_brooh.py`): `reloj_pc` llama a `vigilar_pc()` cada minuto con `virtual_memory().percent`
  y `cpu_percent(None)` (el promedio desde la medida anterior). Con 3 medidas seguidas de 90 % o más avisa «Tu PC va
  lenta». Cada 30 llamadas mide además el disco (`shutil.disk_usage`) y `programas_de_inicio()`, y
  `brooh_acciones.aviso_de_pc(libre, inicio, conocido)` decide: menos del 10 % libre, o una clave nueva frente a
  `inicio_conocido` de la config (la primera vez solo se guarda la lista). Si pasaron `AVISO_LENTA_CADA` segundos
  (30 min) y no estás ocupado, dice una burbuja con `al_tocar`; si estabas ocupado, la lista no se actualiza y el
  aviso se repite. `zona_en` devuelve `"burbuja"` y `accion` la ejecuta con `abrir_ia(orden, enviar=True)`.
  Config: `avisar_pc_lenta` («Avisarme de mi PC»).
- Avisos de entregas (`ventana_brooh.py`): el mismo `reloj_pc` llama a `vigilar_entregas()`. Hay dos turnos al día
  (`turno_entregas`: `"2026-12-22"` y, desde las 17:00, `"2026-12-22 tarde"`) y `entregas_avisadas` guarda el último atendido.
  Un hilo lee la Libreta y manda el resultado con la señal `entregas_leidas`; si su ventana está abierta usa las hojas en
  memoria, porque leer un archivo mientras se guarda hace fallar el guardado en Windows. `agenda.aviso_de_entregas(pendientes)`
  arma el texto, de dos renglones como mucho. Tocar la burbuja llama a `abrir_entrega` y salta el turno de la tarde.
  Config: `avisar_entregas` («Avisarme de mis entregas»).

### «Mi PC» e «Investigar»
- `InterruptorModo` (junto al cuadro de escribir) cambia `modo`: **Mi PC** = `local`; **Investigar** vuelve al modo de
  internet que usabas (`modo_investigar`: `auto` o `nube`).
- En **Mi PC** el cerebro local recibe `HERRAMIENTAS_PC` (tool calling de Ollama). `orden_de(llamada)` convierte cada
  llamada con `COMO_ORDEN` en una frase de `entender()` y la añade como `[[HACER: …]]`; si la herramienta o sus datos
  no son válidos, se descarta. `ofrecer_acciones` solo actúa con `modo == "local"`.
- Permiso: `hay_que_preguntar(accion, modo, del_cerebro, con_documentos)` decide si `hacer_accion` y
  `ofrecer_acciones` muestran la tarjeta «¿Lo hago?». `cambios` pregunta con `accion.permiso` o si lo propuso el
  cerebro; `siempre`, todo menos `SOLO_MUESTRA` (hora, doctor, limpieza); `nunca`, solo si lo propuso el cerebro y la
  conversación tiene documentos. Vaciar la papelera y borrar viven en sus propias tarjetas con botón.
- Nube: `HiloRespuesta.desde_nube()` es el único lugar por donde sale texto a Gemini y aplica `tapar_datos()` a las
  instrucciones y a cada mensaje (`CORREO`, `CONTRASENA`, `NUMERO`: 10 dígitos o más; 13 o más sin «+» = tarjeta).
  `pedir_permiso_nube` enseña el mensaje tapado.
- Bienvenida: la página vacía del chat usa `TarjetaLoQuePuedo` (seis `SUGERENCIAS`, distintas con `ES_MAC`; cada una
  es una orden de `entender()`, `resumir` o `investigar`). Mientras `bienvenida_vista` es falso enseña el permiso y la
  privacidad y esconde el Brooh grande; `enviar_texto` lo marca. `QUE_PUEDES` («¿qué puedes hacer?») muestra la misma
  tarjeta en la conversación, sin cerebro. La página va dentro de `con_desplazamiento`.
- Voz mientras escribe: `al_llegar_trozo` llama a `hablar_mientras_escribe()`, que con `brooh_voz.frases_listas()`
  manda a `Voz.seguir()` las frases completas (40 letras o más, sin cortar código ni `[[…]]` abiertos) hasta
  `TOPE_VOZ` (700). Con `primera=True` le bastan 12 letras, o una coma si ya van 60; después corta en una coma desde 110.
  `Voz` prepara una frase de su `fila` mientras suena la anterior; la voz del sistema usa `enqueue`. `callar()` lo vacía todo.
- `es_de_tu_pc(texto)` (`MI_EQUIPO`: «mi compu», brillo, modo oscuro, programas del inicio): si llega en
  Investigar y el cerebro local está listo, `preguntar()` pasa a **Mi PC** antes de responder y lo avisa.
  `LO_QUE_PUEDE` va en las instrucciones de los dos modos, para que el cerebro sepa qué puede hacer Brooh.
- En **Investigar** `instrucciones(…, con_acciones=False)` usa `SIN_ORDENES` y `internet.hace_falta(…, a_fondo=True)`
  busca cualquier pregunta de verdad, no solo lo de hoy, salvo las que son para Brooh (`A_BROOH`).

### Voz y oído (`brooh_voz.py`)
- `Voz(QObject)`: `decir`, `callar`, `nivel()`. Con la voz natural, `HiloHabla` genera cada frase con
  `motor_voz()` (sherpa-onnx, dentro del programa; se carga una vez y `reloj_soltar` lo suelta tras 2 min callado) y
  `preparar_sonido()` recorta silencios, empareja el volumen y calcula los niveles que animan la boca. `VOCES` son las diez
  voces. Si no está descargada, usa `QTextToSpeech` (winrt / darwin, voz en español).
- `Bocina`: vive en su propio hilo y deja un `QAudioSink` abierto durante toda la respuesta, porque abrir las bocinas tarda
  hasta medio segundo. Cada respuesta tiene un `turno`: lo que llega de un turno viejo se tira.
- Texto a voz: `limpiar_para_voz()` quita Markdown, código y emojis; `como_se_dice()` escribe los números, horas, fechas y
  unidades con palabras (el modelo no sabe leerlos); `partir_frases()` corta en pedazos de unas 100 letras para que el
  primero suene pronto. `es_ingles()` decide el idioma de cada frase.
- `Oido(QObject)`: graba con `QAudioSource` (16 kHz, mono) y detecta el silencio (mide el ruido en los primeros
  0.4 s; termina tras 0.9 s callado, 7 s sin hablar o 25 s en total). `HiloWhisper` transcribe con
  `faster-whisper` (CPU, int8), cargado una sola vez. `preparar_audio()` limpia y nivela antes de transcribir.
- **Qué micrófono**: el ajuste `microfono` guarda el nombre del elegido, o vacío para el del sistema. `microfono(nombre)` (`brooh_voz.py`) lo busca y, si no está conectado, devuelve el del sistema; lo
  usan `Oido` y `EnVivo`. Al conectar o quitar uno (`QMediaDevices.audioInputsChanged`) o al cambiar el ajuste, `Oido.revisar_microfono()` suelta el que tenía si ya no es el que toca, y
  `BroohIA.revisar_llamada()` abre el nuevo en 2 s o menos. No corta una frase que dices con el botón del micrófono.
- **Dos señales del mismo micrófono (Windows)**: `QAudioSource` entrega el sonido ya limpio por Windows y el fabricante, que borran el ruido pero pueden deformar las palabras. `original_de()` abre además el
  original con `MicrofonoOriginal`. En `Oido._recibir(trozo, original)`, el volumen y el eco se miden en la limpia, donde el silencio es silencio y se nota cuándo terminas; `datos`, que es lo que se transcribe y
  donde se reconoce tu voz, guarda la original. Usar solo la original no sirve: el ruido del cuarto no deja notar que terminaste. Si el micrófono no la permite, se desconecta o pasa 2 s sin entregar nada
  (`no_entrega()`), todo sale de la limpia y la vuelve a probar a los 5 minutos. Si solo tarda en abrir, la espera. Medido en una laptop con siete grabaciones de una voz real, cada una cambiada de 8 formas: «Oye Brooh» pasó de 23 a 32 de 32, y las órdenes quedaron igual, 23 de 24. `EnVivo` y Mac usan una sola señal.
- **Un video no reemplaza lo que dices (Windows)**: `MicrofonoOriginal.lee()` entrega el micrófono y, del mismo rato, lo que salía por las bocinas (WASAPI «loopback»). `Oido._guardar()` conserva los dos en memoria y
  `_juntos()` da la frase con hasta 5 s de antes. En su hilo, `HiloWhisper` y `HiloLlamada` llaman a `solo_lo_tuyo()`: `sin_video.py` calcula cuánto tarda en llegar el sonido (o cuánto se adelanta su hora, que Windows a veces marca antes) y, para cada tono, cómo rebota en el cuarto
  (mínimos cuadrados con 12 tomas, tres vueltas en las que pesa menos donde hablabas), y lo resta. Si queda menos de `NADIE_HABLO`, era puro video y no se transcribe. Medido con voces artificiales y el video tan fuerte como la
  persona: de 96 % de palabras mal a 3 %, en 0.1 a 0.4 s. `Oido.suena_algo()` hace que un video cuente como música para cuánto dura la plática. Sin micrófono original no hay resta.
- **Volumen de lo demás**: `BroohIA.acomodar_volumen()` llama a `medios.bajar_lo_demas()`, que deja las otras sesiones de Windows al 10 %. Antes de bajar anota cada volumen en `volumen_de_antes.json`; si Brooh se cierra de golpe,
  `medios.empezar()` los regresa al abrir. Si moviste un volumen, se respeta el tuyo. Solo `main.py` lo prende (`BAJA`), para que una prueba nunca toque el volumen real.
- **Para contestar pronto**, los pasos se enciman. A los 0.3 s de silencio (`ADELANTO`) `Oido` ya transcribe; si sigues hablando, tira
  ese intento. `_oir()` usa una ventana del tamaño de la frase en vez de 30 s y `_escribir()` compara dos opciones (`ancho=2`). Si el texto sale dos veces, `SE_REPITE` lo
  deja en una; si sale vacío, `HiloWhisper` lo hace de la forma normal.
- `leer_frase()` decide el idioma de cada frase: inglés solo si suena a inglés y además se lee como inglés (`es_ingles()`, `EN_INGLES`). `del_ingles()` (`brooh_acciones.py`) convierte
  la orden en inglés en la española que `_entender()` ya conoce. `cuenta()` resuelve cuentas sencillas sin el cerebro.
- `COMO_ES` es su personalidad: pocas reglas y varios ejemplos, que un cerebro pequeño sigue mejor. `ChatIA.al_oido()` agrega al final del mensaje, solo para el cerebro local, el idioma, `EN_SERIO`
  si el tema lo es (`ES_SERIO`) o lo que pasa en tu PC (`Brooh.lo_que_pasa()`, solo lo que toca con la pregunta). Va al final para no romper la parte que Ollama ya leyó.
- `EMERGENCIA` y `PIDE_CHISTE` no llegan al cerebro: tienen respuesta escrita (`AYUDA_YA`, `CHISTES`).
- `HiloPreparar` carga los modelos y la lista de apps antes de que hables;
  `apps_instaladas()` se recuerda 10 minutos. `partir_frases(primera=True)` corta la primera frase donde se toma aire y le junta la que sigue si
  es muy corta («¡Claro!»): sola se acababa antes de tener lista la otra y se oía un silencio. Si pasa, el registro dice «silencio de X s entre frases».
- Si le hablaste, `instrucciones(hablado=True)` cambia el estilo del chat por `HABLADO`: una o dos frases, sin listas.
- `NucleoIA.despertar_para_hablar()` carga el cerebro y le hace leer las instrucciones con `leer_instrucciones()`. Con «Oye Brooh»,
  `seguir_despierto()` lo repite cada 5 minutos solo si cabe en la tarjeta gráfica y `enchufada()`. `revisar_llamada()` lo suelta tras 45 s
  en un juego o sin nadie.
- `saludo_fijo()` pone un «Hola» y su respuesta, que no se ven, antes de tu conversación. El cerebro Estándar solo puede retomar lo leído donde empieza una respuesta suya; sin esto releía
  la mitad de las instrucciones en cada pregunta nueva. La primera palabra pasó de 0.59 s a 0.17 s.
- `frases_listas()` parte lo que va escribiendo. Si la primera frase es larga y no trae comas, empieza a hablar en una pausa natural (`RESPIRO`) entre las letras 18 y 60.
- Si pides un dato (`ES_DATO`) o una explicación (`QUE_ES`), un aviso al final de tu mensaje le pide solo el dato, o una idea clara con un ejemplo. Con el aviso acertó 25 de 25 datos escolares; sin él, 23.
- Hay dos oídos (`OIDOS`): `oido` (Whisper `base`) y `oido_preciso` (Parakeet TDT 0.6B v3, clase `OidoPreciso`, con sherpa-onnx). `carpeta_oido()` usa el preciso si está completo.
  Medido con 80 audios sintéticos con eco y ruido: 6.8 % de palabras mal de lejos y 12.3 % bajito, contra 13.6 % y 22.3 % de Whisper `small`; 0.24 s contra 0.66 s. No usa `pista_oido()`:
  la lista de palabras de sherpa-onnx no mejoró nada y tardaba más del doble.
- **«Oye Brooh»** (ajuste `oye_brooh`, encendido; `oye_de_fabrica` lo enciende una sola vez a quien ya usaba Brooh IA): `BroohIA.revisar_llamada()` decide cada 2 s si toca `Oido.vigilar()` o
  `dejar_de_vigilar()`. No vigila en un juego (`juego_en_pantalla()`) ni si `nadie_en_la_pc()` (`sistema.py`: PC bloqueada o 10 min sin
  tocarla). Al arrancar, `preparar_atajo_ia()` carga Brooh IA si `espera_oye_brooh()`.
- Vigilando, `Oido` solo conserva el último medio segundo hasta que detecta voz. Tras una pausa de 0.5 s, o 2.5 s de voz seguida,
  `HiloLlamada` llama a `leer_llamada()`: Whisper `base` con una ventana de 5 s (unos 170 ms). Lee dos veces: con
  `PISTA_LLAMADA`, que le enseña el nombre, y sin ella, para descartar «Bruno» o «brother» (`OTRO_NOMBRE`). Si es con él, emite `llamado` y
  sigue escuchando con el mismo audio, así no se pierde lo que ya dijiste; si no, tira la frase.
- `Oido._leer()` junta el micrófono en pedazos de 40 ms (`PEDAZO`) y `hay_voz()` pide 1.7 veces el ruido del cuarto. En pedazos de 10 ms el volumen brinca tanto que haría falta pedir más, y con un ventilador no se oiría tu voz.
  En un cuarto callado basta con `VOZ_BAJITA` (30). Si hablas fuerte, el mínimo sube al 12 % de tu volumen, hasta `VOZ_NORMAL` (120), para notar que terminaste. Cuando algo bajito no era para él, `_no_eras_tu()` pide 120 durante `HAY_FONDO` (10 s): a la primera
  si están platicando, a la cuarta en medio minuto si espera su nombre. Medido con 11 voces sintéticas a volumen 120: oye 11 de 11 llamadas; con el mínimo fijo de 120, 1 de 11.
- Si una frase no era para él y no hubo pausa al final (`hilo.callado`), es una tele o una plática: `Oido.fondo` guarda qué tan fuerte sonaba. Desde ahí solo cuenta como voz lo que suene `SOBRE_FONDO` veces más fuerte, y así te oye aunque de fondo sigan platicando. Lo olvida en un segundo cuando el fondo baja.
  Si hubo pausa, lo que siga es otra frase y no tiene que sonar más fuerte: así puedes repetir «Oye Brooh» enseguida.
  Revisar tarda, y mientras tanto sigue oyendo: `_al_revisar_llamada()` solo tira lo que revisó. Si después empezó otra frase (`hilo.sonidos` marca desde dónde), la conserva como la frase siguiente.
  Al descartar una llamada, el registro dice en qué paso, cuántas palabras tenía (nunca cuáles) y qué tan probable le pareció el nombre.
- Mientras te escucha, un sonido de menos de `VOZ_MINIMA` (0.3 s) no cuenta como frase: sigue esperando. Si solo dijiste «Oye Brooh», conserva
  el audio que llegó mientras revisaba. Si no entiende lo que sigue, emite `repite` y escucha otra vez, una sola vez.
- **Platicar sin su nombre** (`platica_seguida`): `BroohIA.empezar_platica()` abre la plática y `sigue_platica()` la alarga cada vez que hablas
  (`PLATICA_CONTIGO`, `PLATICA_CON_TODOS`, `PLATICA_CON_MUSICA`). Mientras dura, `revisar_llamada()` usa `Oido.platicar()` en vez de `vigilar()`: guarda solo
  el último medio segundo hasta que hablas, y cada frase dura 12 s como mucho. `Oido.te_oye()` distingue el micrófono abierto de que estés
  hablando. Emite `sigue` si eso no era para él y `fin_platica` al cansarse.
- **Despedirse**: `despedida()` (`brooh_acciones.py`) devuelve «adiós», «apaga» si además pides que no te oiga, «gracias» si solo diste las gracias, o `None`. Acepta frases de hasta 10 palabras
  hechas solo de despedidas (`_DESPEDIDAS`; en una larga la búsqueda se trabaría) y de hasta 14 que empiecen o terminen con un adiós claro, si no preguntan, cuentan ni piden algo (`_NO_ES_ADIOS`).
  `ChatIA.al_escuchar()` lo revisa antes que nada: calla lo que decía o pensaba y cierra la plática. Si `HiloWhisper` no reconoce tu voz en una frase de menos de 4 s, la lee en tu PC solo para saber
  si es una despedida: si lo es, se va, sin apagar el micrófono; si no, la tira sin guardarla. Si él acaba de decir esas palabras (`Voz.dijo`), `_vale()` lo toma como su eco.
- **Interrumpirlo**: mientras piensa o habla, `revisar_llamada()` abre el micrófono con `Oido.platicar(interrumpiendo=True)`. Con medio segundo de voz, `HiloInterrumpe` averigua quién es
  con `te_interrumpe()` mientras él sigue hablando, y repite cada 0.3 s si no queda claro; si solo parece que eres tú («quizá»), tiene que repetirse.
  `_sin_su_voz()` quita del principio lo que él acababa de decir. Solo si eres tú emite `interrumpe` y `Voz.pausar()` lo calla sin perder lo que faltaba. Si `_vale()` acepta la frase, `ChatIA.interrumpir()` corta al cerebro y a la voz, y atiende lo nuevo
  en `al_soltar_hilo()`; si no, `sigue` y `Voz.reanudar()`. Sin tu voz aprendida (`por_nombre`), pide una corrección, su nombre o una orden que no necesite permiso.
- `sin_interrupcion()` separa la corrección de lo que pides: «no, espera, mejor abre Spotify» → «abre Spotify»; «espera» → «».
- **Su propio eco**: `tonos_de()` mide 14 grupos de tonos cada 0.025 s. `Voz.sonaba()` dice cuáles sonaban en cada momento y `_aprender_eco()` calcula cuánto tardan en
  llegar al micrófono y qué tan fuertes. `sobre_su_voz()` resta ese eco: si sobra bastante (`SOBRE_ECO`, `SOBRA`), es alguien más. La hora se cuenta por el sonido recibido
  (`Oido.hora`), porque si la PC se traba llega junto y tarde. La voz del sistema no da sus tonos: ahí solo compara el volumen.
- **Que su eco no lo calle**: restar el eco no basta con unas bocinas y un micrófono reales. `HiloHabla` guarda una vez cómo suena él (`_QUIEN["suya"]`) y `te_interrumpe()` compara
  a quién se parece más lo que llega, a ti o a él. `_vale()` descarta además lo que repite sus últimas frases (`Voz.dijo`). Medido con audio sintético con eco, distorsión y volumen
  cambiante: de 47 cortes en 178 s a 1. Te oyó 16 de 16 veces, 1.5 s después de que empiezas; antes, 0.8 s. Sin la descarga «Reconocer tu voz» espera a entender la frase.
- Si la voz de Brooh ensució el principio de la frase, `HiloWhisper` relee desde `callado`, cuando él ya no sonaba, y se queda con eso si es una orden.
- **Solo tu voz** (`solo_mi_voz`): `huella_de_voz()` resume una voz en 256 números con WeSpeaker y sherpa-onnx (unos 100 ms).
  Antes le suma un siseo inaudible (`SISEO`): los micrófonos que borran el ruido dejan silencios en cero exacto, y con ellos la misma voz daba 0.17 en lugar de 0.70.
  `guardar_mi_voz()` promedia tres frases, tal cual y como sonarían de lejos (`_de_lejos()`: eco, menos agudos y un ventilador; con micrófonos tipo teléfono, solo tal cual), y las cifra en `mi_voz_<resumen del nombre del micrófono>.dat`, uno por micrófono (`mi_voz.dat` es el de antes, sin micrófono). `mi_voz()` devuelve el del
  micrófono abierto (`_MICRO`) o, si con ese no te conoce, todos. Con los que trabajan a 16 kHz o menos, como los audífonos Bluetooth, las voces se parecen más entre sí y se pide 0.05 más (`PARECIDO_TELEFONO`); `es_tu_llamada()` y `es_tu_voz()` comparan. Se revisa en `HiloLlamada`, después del nombre, y en
  `HiloWhisper`, antes de escribir la frase (salvo para buscar una despedida corta). El micrófono y el atajo no la piden. Límites medidos con voces sintéticas: `PARECIDO_VOZ` 0.42, o 0.33 en frases
  cortas; al llamarlo, `PARECIDO_LLAMADA` 0.28. «Oye Brooh» no alcanza para decidir: con ruido y de lejos, la misma persona da de 0.01 a 0.39 y otra llega a 0.41. Por eso hay dos límites. Desde `PARECIDO_QUIZAS` (0.15) se abre con la llamada `dudosa` y lo que digas después lo decide. Con menos no se abre: sigue vigilando y, durante `ESPERA_DUDA` (8 s), `HiloLlamada(pendiente=True)` abre si la frase siguiente es tuya. Si lo llaman otra vez en ese rato, se abre con la llamada `dudosa`: `HiloWhisper` decide con lo que digas y, si no eres tú, `Oido.dudo`. La llamada aceptada se queda en memoria para comparar lo que sigue: sonó en el mismo cuarto. También las últimas 6 frases seguras de ese micrófono (`_QUIEN["hoy"]`): las que se parecen al menos 0.50 (`PARECIDO_SEGURO`) a la voz guardada, para que otra persona no se cuele poco a poco. `es_tu_voz()` compara con la mezcla de todo eso. Medido con 15 voces sintéticas en ocho condiciones: te reconoce 98 de cada 100 frases, antes 83, y se le cuelan 12 ajenas, antes 6. De lejos y con ruido, 9 de cada 10, antes 4. Se probó restar el parecido con un grupo de voces ajenas: con voces de otro tipo dejaba pasar al 40 %. Si descarta una frase en plena plática, `Oido.ajeno` lo avisa una vez por respuesta. No es una contraseña: lo que cierra o cambia algo sigue pidiendo tu clic.
- **La llamada al final de la frase**: si hablabas o algo sonó menos de medio segundo antes, la frase no empieza con «Oye Brooh». Cuando `leer_llamada()` dice que no, `HiloLlamada` lee otra vez solo lo que va después de la última pausa corta (`lo_ultimo()`) y compara tu voz solo con ese pedazo.
  Simulado con grabaciones de una persona: oye 29 de 33 llamadas dichas justo después de hablar, antes 9 de 19, sin aceptar nada nuevo en 242 pedazos de plática y ruidos. No cubre «Oye Brooh, abre YouTube» dicho de corrido después de otra frase.
- **Llamadas inventadas**: con la pista, Whisper escribía «Oye Brooh» en 40 de 76 sonidos sin voz. `leer_llamada()` exige una segunda señal, y basta con una:
  1. la lectura sin pista suena al nombre (`SUENA_A_BROOH`);
  2. a Whisper le parece probable que después de «oye» siga «bro», aunque escriba otra cosa (`_que_tan_bro()`, desde `BRO_MINIMO`);
  3. la lectura del oído preciso suena al nombre.

  Si tienes el oído preciso, siempre revisa la frase y puede descartarla (`OTRA_COSA`: «oye, ven», «oye, voy»). También rescata el nombre pegado (`PEGADO`: «Oyebro») y «Oye, pero sube el
  volumen» (`OYE_PERO`). Medido con nueve voces sintéticas a tres distancias: oye 198 de 216 llamadas, antes 190, y abre por error 16 de 540 frases parecidas, antes 48. De muy lejos y con eco
  sigue fallando mucho: 6 de 18 con frases nuevas.

  La segunda es para voces con eco o de lejos, donde escribe «Oye, no». Medido con cuatro grabaciones de una persona, cambiadas con eco, ruido, música o una tele encima: subió de 29 a 38 de 42 llamadas, sin aceptar ninguno de 42 ruidos. En 469 pedazos de plática y tele sintética acepta 12, los mismos que sin ella: todos dicen algo casi igual, como «Oye, brujo» u «Oh, bro». Con tu voz guardada, además tiene que sonar a ti.
- `Oido.cancelar()` también suelta la frase que se estaba entendiendo: si callas a Brooh, esa orden ya no se hace.
- `Voz.frase` es lo que suena en este momento, escrito como en el chat. `Voz.fila` guarda pares (lo que se dice, lo que se escribe).
- `modelo_oido()` guarda los modelos cargados: el preciso puede entender mientras el normal espera la llamada.
- Con `por_llamada`, `ChatIA.modo_permiso()` sube el permiso «nunca» a «cambios».
- **Tareas, avisos y memoria** no dependen del cerebro: `entender()` prueba primero `recados.py`, y `herramienta_desde_ia()` devuelve el texto de la respuesta. `ChatIA.responder_aqui()` lo guarda con
  `solo_pc`, y `sin_privados()` quita esos mensajes de lo que va a la nube. Los avisos viven en `config["avisos"]` (`[fecha, texto, hablado]`); `revisar_avisos()` los dice a su hora.
- `entender_todo()` separa dos o tres órdenes unidas («sube el volumen y pon música»), solo si cada parte es una orden.
- `Memoria.aprender()` guarda hechos con una clave: el nuevo reemplaza al viejo. Al cerebro local solo se le dan fijos el nombre y las preferencias; lo demás, con `lo_que_viene_al_caso()`.
- Si una frase puede no tener sentido, `al_oido()` agrega `SI_NO_SE_ENTIENDE` y ese turno usa temperatura 0. Si el cerebro contesta `NADA`, sale `NO_ENTENDI`.
- `SENCILLOS`: al Mini se le dan instrucciones cortas (`COMO_SENCILLO`), sin ejemplos, porque los copiaba. Si la frase claramente pide algo (`PIDE_ALGO`), no se le ofrece contestar `NADA`.
- `Memoria.lo_que_me_contaste()` contesta «¿qué estudio?» y «¿cuándo es mi examen?» sin el cerebro.
- `PRESUME` detecta que el cerebro dice que anotó algo sin usar la herramienta: el chat avisa que no quedó anotado.
- `esperar_ollama()`: con Ollama cerrado, lo abre una vez y contesta la última pregunta cuando está listo (30 s como máximo).
- `adivinar()` (`brooh_acciones.py`) da el nombre que mejor suena como lo que dijiste y qué tanto, de 0 a 1. `_formas()` prueba cada nombre completo, sin lo que sobra
  («Microsoft», «Launcher») y como lo diría alguien en español (`DICHO_EN_ESPANOL`: «Steam» → «estim»). `accion_abrir()` lo abre desde `PARECIDO_NOMBRE`, pregunta desde
  `PARECIDO_DUDA` y, si no, marca `datos["duda"]`. Sin «abre» o platicando pide `PARECIDO_SEGURO`.
- Con `duda`, `ChatIA.adivinando` le pasa al cerebro local `que_hay_para_abrir()`. Si contesta «abro Paint» sin usar la herramienta, `app_mencionada()` pone el botón.
- `_APPS` guarda `nombres`, `tuyas` (íconos del escritorio y juegos) y `carpetas`. `sin_repetir()` (`brooh_voz.py`) deja una vez lo que Whisper escribió varias.
- `pista_oido()` y `corregir_oido()` (`brooh_acciones.py`): la pista le da a Whisper el vocabulario de tus órdenes y los nombres de tu escritorio, y después
  se corrigen los nombres mal oídos comparándolos con tus apps.
- `_de_brooh()` y `_de_musica()` (`brooh_acciones.py`) reconocen las herramientas, los ajustes y la música en frases naturales; las preguntas («qué es un
  PDF») van al cerebro. Dan una `Accion` de tipo `herramienta` con `cual`: `comando` (una clave de `comandos.py`), `ajuste` (`aplicar_ajuste()`) o
  `musica`, y la hace `herramienta_desde_ia()`. `HERRAMIENTAS_PC` ofrece lo mismo al cerebro local.
- `apps_instaladas()` junta los accesos directos, `Get-StartApps` y `_juegos()` (las fichas de Steam y Epic). Los verbos que también se dicen platicando
  (`PLATICA`) solo abren algo que esté en esa lista.
- `HiloDescargaVoz(que)`: descarga la voz (`voz`: `supertonic-3.tar.bz2`, ~123 MB, con huella SHA-256) o el oído
  (`Systran/faster-whisper-base`, ~145 MB, o `parakeet-v3.tar.bz2`, ~466 MB, con huella SHA-256) a `~/.brooh/voz/`, escribe a `.parcial` y renombra al
  terminar. `COMPRIMIDOS` dice qué archivos se sacan de cada paquete, por nombre, y al final `borrar_vieja()` quita lo de antes.
### Descargar todo con un sí
- `NucleoIA.preparar_todo()` guarda `preparar` en los ajustes y `seguir_preparando()` da el siguiente paso cada vez que algo cambia: las piezas de voz una por una y, a la vez, Ollama y su cerebro. Al
  abrir Brooh con `preparar` encendido, continúa. `tropezar()` espera un minuto antes de reintentar y `todo_listo` avisa una sola vez.
- `HiloOllama` (solo Windows) baja `OllamaSetup.exe`, comprueba con `lo_firmo_ollama()` que la firma sea válida y de Ollama, y lo instala en silencio, sin permisos de administrador. Si la firma
  no coincide, borra el archivo. En Mac se guía al usuario.
- Las descargas de voz siguen donde se quedaron (`Range`). `Asistente.pintar_descargo()` enseña tamaños y origen antes de aceptar. Pruebas: `prueba_descargas.py`.
### Plática en vivo (`en_vivo.py`)
- `EnVivo(QObject)`: una conexión `QWebSocket` cifrada con Gemini Live (`gemini-4-live`). Solo conecta, oye y suena; lo que se dijo lo decide `ChatIA`. Se importa la primera vez que se usa.
- `NucleoIA.quiere_en_vivo()`: ajuste `en_vivo`, clave y edad confirmada. `BroohIA.al_llamado()` escoge entre la plática en vivo y la de tu PC. Con una llamada `dudosa` no se conecta: `ChatIA.al_escuchar()` la abre cuando la frase siguiente resultó ser tuya, y le pasa ese audio.
- Se elige en `PanelVoz.crear_quien()`: **Gemini** guarda `en_vivo` en verdadero y **Brooh IA**, en falso. Se puede elegir sin clave: avisa, y contesta el de tu PC. En pantalla, `Hablando` mezcla su luz
  con `LUZ_GEMINI` mientras `ChatIA.en_vivo()`.
- `ChatIA.platicar_en_vivo()` le quita el micrófono al `Oido` y pasa lo que ya dijiste (`antes`). Nada se manda hasta que llega `setupComplete`.
- Señales: `oyo` (lo que llevas dicho; ahí se revisan emergencias y despedidas), `dijo` (un turno completo), `pidio` (una herramienta), `acabo` y `termino(motivo, fallo)`.
- Despedirse: al oír un adiós, `EnVivo.despedirse()` espera un segundo o a que Gemini conteste, por si la frase seguía («ya me voy… a bañar»). Después solo manda silencio y lo que se oiga ya no lo
  detiene (`ya_no_oye`). Cuelga cuando Gemini se despide, a los 3 s si no contesta, o a los 8 s como mucho (`PARA_DESPEDIRSE`). Gemini también puede terminarla con la herramienta `despedirse`.
- Herramientas: `HERRAMIENTAS_EN_VIVO`. Pasan por `orden_de()` → `brooh_acciones.entender()` → `hacer_accion()`, y `responder()` le dice a Google cómo le fue. Con «No preguntar» se
  usa `cambios`. `NO_VA_A_LA_NUBE` se enseña escrito y no se manda.
- Eco: mientras suena, a Google le va silencio. `_averiguar()` compara voces en tu PC con `HiloInterrumpe`; si eres tú, `interrumpir()` lo calla y manda lo que dijiste encima.
- Si falla, `no_antes` evita reintentar: 2 minutos, o 10 si Google rechazó la clave o llegó a su límite. `BroohIA.al_terminar_en_vivo(True)` sigue con el `Oido` de siempre.
- El registro guarda el código de cierre, nunca la clave ni lo que se dijo. Pruebas: `prueba_en_vivo.py`.
### Brooh habla desde su lugar (`hablando.py`)
- `Hablando` es otra de las clases de las que hereda `Brooh`. Se ve solo si `BroohIA.espera_llamada()`: «Oye Brooh» encendido.
- `en_su_lugar()` dice si Brooh está a la vista. Si no, `BroohIA.al_llamado()` abre el chat, como con el atajo.
- Despierto, `platica_despierto()` (0 a 1) cambia su pantalla por la plática y al terminar regresa lo que había; `_medidas_despierto()` acomoda todo adentro.
- El chat sigue siendo quien contesta. Avisa con `ChatIA.dice(quien, texto)` y `ChatIA.pregunta(tarjeta, titulo)`; `asomar()` lo abre cuando algo
  solo cabe ahí, y `AL_CHAT` reconoce «vamos al chat».
- `pintar_enjambre()` dibuja sus ojos en un aro de luz mientras platican, y al hablar la esfera de luces con su corona. `voz_k` mezcla cuatro estados (`espera`, `oye`, `piensa`, `habla`) y `voz_amp` es la fuerza de
  la voz. `VOCES_LUZ` tiene el color y el tamaño por apariencia. Arriba crece su aparato y baja una placa (ver «Brooh arriba»); enrollado en un costado, crece un lente solo mientras platica.
- `medidas_voz()` calcula todo una vez por cuadro. Al platicar el reloj baja a unos 40 pasos por segundo, para dejarle el procesador al cerebro.
- El permiso se toca, no se dice: otra voz no puede aprobarlo.
- La × llama a `BroohIA.dejar_de_platicar()`. «Ya no me escuches» llama a `escuchar_siempre(False)` y guarda `voz_a_mano`. El micrófono está entre los botones rápidos en los dos casos.
- `VentanaAjustes.repartir()` pone `BroohIA.ajustes_para()` (los mismos paneles del chat) dentro de la sección Brooh IA. Se esconde mientras la ventana se anima.
- Pruebas: `prueba_hablando.py`.
## Progreso y Brooh vivo (secciones 7 y 9)
- `~/.brooh/progreso.json`: `enfoque` {día: minutos}, `hechas` {día: n, de versiones anteriores}, `xp`. `calcular_racha` cuenta días
  seguidos con enfoque o tareas hechas; `nivel = xp // XP_POR_NIVEL + 1`.
- `Brooh.registrar(tipo, cantidad)` suma progreso y XP y lanza burbujas/confeti al subir de nivel o de racha.
- Burbujas: `decir(texto, segundos, importante)` con límite de 25 s; `pintar_burbuja` usa la caja de diálogo del recorrido.
  El tiempo de escritura se suma a `segundos`.
- Confeti: partículas con gravedad (`lanzar_confeti`, `mover_confeti`, `pintar_confeti`).
- Tablero: `zonas_tablero` / `pintar_tablero` en la pantalla de inicio cuando no hay música.
- Pantalla `respirar`: `CICLO_RESPIRAR` (4/2/6 s, 5 ciclos) y `fase_respirar`.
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
  `tiene_palabra` busca palabras completas («mario» no salta en «mariposa»);
  `nombra_sitio` hace lo mismo con `ENTRETENIMIENTO`. El permiso vale para ese video o ese título de página.
- **v32 (escudo):** `clasificar_ventana(titulo, tema)` → `ok` | `distrae` | `duda` con `ENTRETENIMIENTO`
  y `PALABRAS_DE_ESTUDIO`; `ventana_adelante()` (hwnd, título, programa); `cerrar_distraccion` envía Ctrl+W
  solo si la ventana sigue al frente con el mismo título y es un navegador (`NAVEGADORES`), si no la minimiza.
  `Brooh.revisar_distraccion` (cada segundo), `AvisoDistraccion` (tarjeta sin foco), `respuesta_aviso`.
  `SesionEnfoque.aviso`, `permitidos`, `cerradas`. Config `cerrar_distracciones`.
- Luz: `FRANJAS`, `franja()`, `INTENSIDADES`, `VentanaFoco.poner_luz`; config `luz_enfoque`,
  `intensidad_enfoque`, `brooh_calido`. `aplicar_calidez` y `preparar_imagenes` (imágenes al tamaño exacto
  según `devicePixelRatioF`, con los ojos teñidos de noche).
- `VentanaFoco`: una ventana por monitor, `WindowTransparentForInput`, degradado radial azul y
  `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` para no salir en capturas. Lista global `_FOCOS`.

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
- La presentación (`IntroBrooh`) se reemplazó en la Beta 4 por el saludo del personaje (`actor.py`).
- Vistas: `VISTAS_ISLA`, `ANCHOS_ISLA`, config `vista_islas`; `ancho_isla()` animado (`animar_vistas`);
  barrita `pintar_barra_vista` / `zonas_barra_vista` (zonas `vis_menos_*` y `vis_mas_*`).
- Mac: `ES_MAC`, `applescript()`, `LectorMusicaMac` (reemplaza a `LectorMusica`), `ventana_adelante_mac`,
  `cerrar_distraccion_mac`, `AGENTE_MAC` (LaunchAgent), `siempre_visible_en_mac`, `arriba_de_la_pantalla`.
- **Clics (`dejar_pasar_clics`).** Qt cuenta con que macOS deje pasar los clics por lo transparente, y desde Sonoma falla: la ventana transparente se queda con todos.
  Por eso `Actor` y `MiniBrooh` encienden y apagan `ignoresMouseEvents` en cada cuadro, según dónde está el mouse, y `Brooh` 12 veces por segundo con `se_ve_en`: dibuja solo el punto del
  mouse y se queda con el clic si ahí hay algo pintado, como hace Windows. `setMask` no basta: recorta el dibujo, pero sus piezas llevan aire para la sombra y los movimientos.
  Una ventana transparente nueva que se ponga encima de otra necesita lo mismo, o `Qt.WindowTransparentForInput` si nunca se toca.
- **Niveles.** Solo Brooh, sus islas y su personaje van en el 25 (`arriba=True`), sobre la barra de menús. Las ventanillas se quedan en el de Qt (0, u 8 si están fijas),
  porque los cuadros de macOS van en el 8 y quedarían escondidos. `encima_de_su_ventana` pone al mini justo sobre su ventanilla, y `traer_brooh_al_frente(ventana)` la enseña aunque macOS no active a Brooh.
- **Nada de esperar a macOS en el hilo que dibuja.** AppleScript puede tardar segundos, sobre todo mientras pregunta por un permiso. El volumen y la música viven en `LectorMusicaMac`
  (`_VOLUMEN_MAC` guarda el último nivel y tu pedido). `app_adelante_mac()` usa `NSWorkspace` y `ventanas_de_mac()` usa Quartz: contestan al instante y sin permisos. El título de la pestaña se lee
  en otro hilo y `ventana_adelante_mac()` da el último.
- **Permisos.** macOS los ata a la firma, que cambia con cada construcción. `olvidar_permiso_viejo()` borra el de pantalla una vez por copia instalada para que vuelva a preguntar.
  `ip_de_mac()` lee la dirección con psutil porque un socket UDP pide el de Red local. Sin el de Documentos, la Libreta y Del celular abren y dicen cómo darlo (`SIN_DOCUMENTOS`).

## Conversión en Mac
- `APPS_APPLE` (word→Pages, powerpoint→Keynote, excel→Numbers), `app_apple_instalada` y
  `convertir_con_apps_apple` (AppleScript `open` + `export … as PDF`). En `convertir_varios`, en Mac se usa
  después de LibreOffice.

## Dibujos guardados (`utilidades.py`)
- `dibujo_guardado(pintor, clave, rect, aire, dibujar, cuadro=0)` pinta una pieza y, si sale dos veces igual, la guarda como
  imagen y desde ahí solo la pega. La usan los materiales (decorador `guardada` de `materiales.py`), los íconos y los fondos.
  - `clave` debe tener **todo** lo que cambia su aspecto; si falta algo, se verá un dibujo viejo. `aire` es lo que mide su sombra.
  - Si la pieza crece, estira la última imagen y al quedarse quieta vuelve la nítida.
  - Mientras se guarda una pieza, las que lleva adentro se dibujan directo, para que no quede guardada una estirada.
  - Lo que se mueve despacio pasa un número en `cuadro` (por ejemplo 6 por segundo) en vez de dibujarse en cada paso.
  - La función que dibuja no debe contar con que el lápiz o el relleno del pintor queden cambiados al terminar.
- Guarda como mucho `MEGAS_DE_DIBUJOS` y olvida lo que hace más tiempo no se usa. `aplicar_tema()` llama a `olvidar_dibujos()`.
- `calentar_letras()` (`temas.py`) busca al arrancar un símbolo que la letra no tiene: la primera búsqueda tarda cerca de medio
  segundo en Windows, y así no ocurre al abrir una ventana.

## Ventanas de Ajustes y Políticas (1.0 Beta 2)
- `VentanaPintada`: base de las ventanas propias (tarjeta de vidrio con sombra, arrastre por el título, ampliar, ✕ y
  `Esc`, botones con relieve que se hunden y hacen "pop"). Cada subclase define `zonas()`, `al_tocar()` y
  `pintar_contenido()`; `al_tocar()` debe pasar a la base lo que no conoce. `hacia(control, meta)` da la posición de una marca
  que se desliza con resorte, como la de `segmentos()`. La zona `fijar` (chincheta) cambia `banderas()`: fijada es
  `Tool` y encima de todo; suelta, una `Window` normal. Se guarda en `config["fijadas"][<clase>]`.
  Con cada bombo de tu música, `pintar_tarjeta` va seguida de `Brooh.pintar_onda()`. `recordar(clave, calcular)` guarda
  lo calculado durante un cuadro (la Libreta lo usa en `zonas`, `partes` y `temas_de`): antes se calculaba hasta 36 veces.
  Cada ventana se llama «<TITULO> - Brooh» para la barra de tareas. `icono_del_estilo()` carga todos los tamaños del `.ico`, y
  `main.py` fija el `AppUserModelID` «Brooh.Brooh» en Windows: la barra no muestra «python» ni un ícono estirado.
- `VentanaAjustes`: secciones (`SECCIONES`) y filas por sección (`filas()`): `interruptor`, `segmentos`,
  `boton` o `texto`. Cada cambio llama a `Brooh.aplicar_ajuste(clave, valor)`, que guarda la configuración y
  enciende/apaga lo que haga falta.
- `VentanaPoliticas`: la bienvenida. Se muestra antes de arrancar si `config["politicas"] != POLITICAS_VERSION`.
  Es una lista de pasos (`PASOS_PRIMERA_VEZ`: hola, aspecto, lugar, trato, privacidad, listo, politicas; o
  `PASOS_ACTUALIZACION`: novedades, politicas si ya había aceptado una versión anterior). `ir()` cambia de paso
  con `k_paso` (entra deslizándose) y `pintar_<paso>()` dibuja cada uno. En «aspecto», `cambiar_estilo()`
  aplica el tema al instante; `colores_de_estilo()` y `pintar_ojos_con()` dibujan la vista previa de cada estilo.
  Lo que marcas en «listo» se guarda en `pasos_elegidos`.
- **Primeros pasos** (`primeros_pasos.py`): `main.py` (`acompañar`) la abre 5 s después del recorrido, o tras una actualización
  con novedades. Para agregar un paso: una línea en `PASOS`, a dónde lleva en `Brooh.dar_paso()` y `Brooh.hecho(clave)` en el
  lugar donde se usa de verdad; `pasos_hechos` lo recuerda. `paso_hecho()` mira el estado real del correo y de Brooh IA. Lo
  elegido en la bienvenida va primero, y con Brooh IA elegida `dar_paso("ia")` la activa y salta la pregunta. Es una ventana
  normal (`FIJADA = False`) para que las herramientas se abran encima.
- **Escala:** `config["escala"]` → `QT_SCALE_FACTOR` (0.85 / 1.0 / 1.25 / 1.5), fijado en `__main__` antes de
  crear `QApplication`; `reiniciar_brooh()` relanza el programa.
- **Un solo Brooh:** `main.py` pide `tomar_candado()` (`sistema.py`) sobre `~/.brooh/brooh.lock` antes de cargar nada.
  Es un candado del sistema (`msvcrt` o `fcntl`): se suelta solo aunque Brooh se cierre de golpe. Si está tomado, avisa
  y sale; con `--reinicio` espera hasta 30 s a que el anterior termine.
- **Arranque:** se construye `Brooh()` y después saluda `actor.entrar(al_terminar)`, así la carga no traba la animación.
  Lo que tarda en cargar (Brooh IA, sus atajos y los avisos de la agenda) pasa por `Brooh.sin_estorbar()`, que espera a que no haya ninguna escena.
- **Cierre:** `marcar_salida()` es lo primero que corre en `aboutToQuit` y esconde todas las ventanas. Los hilos pueden tardar
  varios segundos en acabar (un modelo de voz a medio cargar no se puede cortar) y así no se ve nada congelado.

## Manual, estilos y vistas (1.0 Beta 2)
- `PAGINAS_MANUAL`: lista de páginas `(título, [párrafos])` («• » viñeta, «» » subtítulo). `VentanaManual`
  (hereda de `VentanaPintada`) muestra dos hojas por pliego; `giro` anima la hoja que se dobla y `abre` la
  apertura del libro.
- Estilos: ver «Temas y estilos». `acento_de_luz()` da el color del enfoque según el estilo (en Estándar,
  el de la hora). `dibujar_simbolo()` dibuja ⏮ ⏯ ⏭ ■ − + con formas (no depende de la fuente).
- Islas siempre visibles: `empuje_islas()` las corre a los lados cuando Brooh despierta (de píxel en píxel, para que sirva lo que guardó `dibujo_guardado()`), `pintar_islas()` las
  dibuja sin depender de `sueño`, y `piezas_islas()` las suma a la máscara despierto/animando. `ALTOS_ISLA`
  da el alto por vista; `pintar_mucho_*()` dibuja la vista Mucho de cada isla.
- Vistas de islas: `rect_barra_vista()` crece hacia afuera del mando y evita los botones rápidos;
  zonas `vis_<isla>_<0|1|2>`.
- Enfoque: `zonas_enfoque()` (`e_menos`, `e_mas`, `dur_25/45/60`, `e_empezar`), `PASOS_MINUTOS` y
  `pintar_boton_redondo()` (botón-esfera 3D).

## Sonidos (1.0 Beta 2)
- `_timbre(material)` define el instrumento de cada apariencia y `_recetas(material, volumen)` arma `encender`, `aviso`,
  `listo`, `exito`, `hola`, `adios`, `objeto` y los de la maleta (`abre`, `cierra`, `saca1`…`saca5`, `mete1`…`mete5`); `_onda()` los convierte en WAV (con entrada y salida suaves y sin agudos)
  dentro de `~/.brooh/sonidos/`, uno por material y volumen.
- `Sonidos.sonar(nombre)` reproduce con `QSoundEffect` en Windows y `NSSound` en Mac. Respeta `config["sonidos"]`,
  y dos sonidos a menos de 0.25 s suenan como uno. Con No molestar callan los avisos y saludos; lo que pediste tú sí suena.
- `Brooh.accion()` y `VentanaPintada.mouseReleaseEvent()` preguntan a `sonido_de(zona)`: solo devuelve `encender`, al prender un interruptor.
- Si cambian las recetas, sube `VERSION_SONIDOS`: los `.wav` anteriores se borran solos.

## Datos
| Archivo | Uso |
|---|---|
| `~/.brooh/config.json` | Configuración (`CONFIG_BASE` define los valores por defecto) |
| `Documentos/Brooh/Libreta/` | La Libreta: hojas `.hoja`, tareas, PDF de entrega y `libreta.json` (colores) |
| `Documentos/Brooh/Del celular/` | Lo que mandaste desde tu celular |
| `~/.brooh/agenda.json` | Agenda: `calendarios` (nombre, enlace cifrado, color, eventos), `hechos` y `nuevas` sin avisar |
| `~/.brooh/correo.json` | Correo: cuenta, clave cifrada (o `llavero`), `avisados` y `quitados` |
| `~/.brooh/brooh.log` | Registro: acciones, conversiones y errores |
| `~/.brooh/ia/` | Brooh IA: `ajustes.json` (la clave va cifrada o en el Llavero), `conversaciones.json`, `perfil.json`, `recuerdos.json`, `aprendido.json` (lo que notó al platicar) y `documentos/` |
| `~/.brooh/voz/` | Descargas opcionales de voz: `supertonic-3/` (la voz natural), `whisper-base/` y `parakeet-v3/` (los oídos), `quien-habla/` y `mi_voz*.dat` (tu voz en números, cifrada, un archivo por micrófono) |
| Registro `HKCU\...\Run\Brooh` | Inicio automático con Windows |

## Dependencias
| Paquete | Para qué |
|---|---|
| PySide6 | Interfaz, dibujo, hilos, bandeja |
| PyInstaller | Construir el `.exe` (solo para desarrollo) |
| pypdf | Unir, dividir, rotar y contraseñas |
| cryptography | Contraseñas seguras (AES-256) |
| segno | El código QR de Del celular |
| winrt-Windows.Media.Control | Leer y controlar la música (control de medios de Windows) |
| pycaw, comtypes | Volumen y medidor de sonido por app; escuchar los bajos (`bajos.py`) y el micrófono sin filtros (`microfono_original.py`); bajar las demás apps mientras Brooh oye (`medios.py`) |
| numpy (opcional) | Los bajos de la música y quitarle a tu voz lo que suena. Sin numpy, Brooh late con el medidor de volumen |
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
| sherpa-onnx (Apache 2.0) | Motor de la voz natural y del oído preciso (Parakeet, CC BY 4.0) de Brooh IA. El modelo Supertonic 3 (OpenRAIL-M, int8) se descarga desde Brooh. También mueve el modelo que reconoce tu voz (WeSpeaker ResNet34-LM, CC BY 4.0) |
| Ollama (programa externo, opcional) | Cerebro local de Brooh IA; el modelo se descarga desde Brooh. Modelos: `qwen2.5` 1.5b/14b y `qwen3.5:4b` (Apache 2.0) y `llama3.2:3b` (Llama 3.2 Community License) |
