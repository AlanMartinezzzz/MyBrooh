# Arquitectura

## Resumen
Brooh es una aplicación de escritorio en **Python** con **PySide6** (Qt 6).
Todo el programa vive en un archivo: `Broo/main.py`.

```
QApplication
└── Isla (QWidget)             ventana sin bordes, transparente, siempre encima
    ├── QTimer (cada 12 ms)     → tick()        actualiza estado y animaciones
    │                           → paintEvent()  dibuja todo con QPainter
    ├── QSystemTrayIcon          ícono y menú en la bandeja
    └── Trabajo (QThread)        convierte a PDF en segundo plano
```

## Organización de `main.py`
| Sección | Contenido |
|---|---|
| Ajustes | Tamaños, colores, zonas y constantes |
| Inventario y pantalla | Lista `INVENTARIO`, `R()` y posiciones (`ARRIBA`, `BARRA_Y`, `BARRA`, `VISTA`) |
| Utilidades | `lerp`, `limitar`, `suave`, `rebote` |
| Configuración | `cargar_config`, `guardar_config` |
| Iniciar con Windows | Funciones del registro de Windows (`winreg`) |
| Conversión | `buscar_libreoffice`, `correr`, `convertir_a_pdf`, `registrar_error`, clase `Trabajo` |
| Isla | Clase `Isla`: ventana, animación, dormido, pantalla, mouse, arrastrar y soltar, cola |
| Arranque | Crea `QApplication`, la `Isla` y arranca el bucle de eventos |

## Bucle de animación
La ventana real tiene **tamaño fijo** (`WIN_W × WIN_H`). Lo que crece es la isla que se dibuja adentro.
Así la animación es fluida y no depende del sistema de ventanas.

En cada `tick()`:
1. Revisa si el mouse está sobre la isla y decide si debe estar abierta.
2. Mueve `self.p` (0 = cerrada, 1 = abierta) con un resorte: velocidad `pv`, atracción `0.32`, freno `0.68`.
3. Actualiza la **máscara** (`setMask`) para que los clics fuera de la isla pasen a las ventanas de abajo.
4. Avanza el inventario (`inv_ms`), el brillo y las sacudidas de las casillas, y el parpadeo del mando.
5. Pide redibujar con `update()`; dormido y quieto redibuja menos para ahorrar batería.

## Brooh dormido
Cuando `self.p` es casi 0, `paintEvent` llama a `pintar_dormido()`:
- `dormido_base.png`: trapecio + sombra + Brooh en relieve. Las sombras neumórficas ya vienen
  dibujadas en la imagen (se generan con `diseño/generar_dormido.py`), porque calcular desenfoques
  en cada cuadro sería lento.
- `dormido_ojos.png`: ojos cerrados con brillo; su opacidad sube y baja con `sin(t)` para que "respiren".
- Las "z" se dibujan con texto.
La variable `sueño = 1 - clamp(p * 3)` hace la transición: el trapecio se desvanece y la isla aparece.

## Brooh despierto (la pantalla)
- `despierto_base.png` (pre-generado): la pantalla de vidrio con su sombra, borde y reflejo.
- `pintar_despierto()` dibuja encima la barra (`boton_barra`, `dibujar_icono`) y el contenido (`pintar_pantalla`).
- Coordenadas: `R(x0, y0, x1, y1)` ubica rectángulos dentro de la pantalla (`PANT_X` = borde izquierdo).
  Posiciones en `ARRIBA`, `BARRA_Y`, `BARRA`, `SEPARADOR_X`, `VISTA`.
- Al despertar, `paintEvent` escala todo desde arriba al centro (`escala_despierto()`): la pantalla "crece" del trapecio.
- La máscara usa `despierto_silueta.png` para que los clics fuera de la pantalla pasen a las ventanas de abajo.

## Pantallas (`self.vista`)
| Vista | Qué muestra la pantalla | Se llega desde |
|---|---|---|
| `inicio` | Los ojos grandes | Al despertar, o con ✕ |
| `word_pdf` | Zona para soltar archivos y botones | Botón 📄, o soltando archivos |
| `config` | Interruptores y Vista | Botón ⚙ |
| `pronto` | Herramienta "Próximamente" | Botones bloqueados |
| `aviso` | Mensaje corto (1.6 s) | Vista: Centrar o Tema |

**Clics:** `zonas()` devuelve los rectángulos clicables (en coordenadas de la ventana). `zona_en()` encuentra cuál
tocó el mouse y `accion(nombre)` ejecuta lo que corresponde.

## Estados de la conversión (`self.estado`)
```
reposo ──Convertir──▶ convirtiendo ──éxito──▶ listo
   ▲                       │
   └──Quitar / Otro──── error ◀──falla──┘
```

## Conversión a PDF
1. **LibreOffice** si está instalado (`soffice --headless --convert-to pdf`), con un perfil temporal propio.
2. Si no, **Microsoft Word** controlado por PowerShell (`SCRIPT_WORD`), en solo lectura y sin avisos.
3. Todo programa externo pasa por `correr()`, que tiene un límite de `TIEMPO_MAX` segundos.
4. La conversión corre en el hilo `Trabajo` para no congelar la animación. Avisa con las señales
   `avance` y `termino`.

## Datos
| Archivo | Uso |
|---|---|
| `~/.brooh/config.json` | Configuración (`CONFIG_BASE` define los valores por defecto) |
| `~/.brooh/errores.log` | Errores de conversión con el detalle completo |
| Registro `HKCU\...\Run\Brooh` | Inicio automático con Windows |

## Dependencias
| Paquete | Para qué |
|---|---|
| PySide6 | Interfaz, dibujo, hilos, bandeja |
| PyInstaller | Construir el `.exe` (solo para desarrollo) |
| LibreOffice o Microsoft Word | Conversión a PDF (programas externos) |
