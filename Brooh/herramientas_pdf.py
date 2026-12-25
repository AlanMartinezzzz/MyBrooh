"""Sección 6: convertir, unir, dividir, rotar, firmar, aligerar PDF y el hilo de trabajo.
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import *
from config import *
from seguridad import aps
from PySide6.QtGui import QImageReader
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  6. HERRAMIENTAS PDF
# ------------------------------------------------------------------
# Hay 3 formas de convertir, en este orden:
#   1) Imágenes  -> las dibuja el propio Qt en un PDF (no necesita nada instalado)
#   2) LibreOffice (gratis) si está instalado
#   3) Microsoft Office (Word, PowerPoint o Excel) manejado "a control remoto" con PowerShell
#
# Los scripts de PowerShell abren el archivo en SOLO LECTURA y sin ventanas de aviso, así Office nunca
# se queda esperando una respuesta invisible. Las rutas llegan por variables de entorno
# para no tener problemas con espacios, acentos o comillas en los nombres.
def tipo_de_archivo(ruta):
    """'word', 'powerpoint', 'excel', 'imagen', 'pdf' o None si Brooh no lo acepta."""
    extension = Path(ruta).suffix.lower()
    for tipo, extensiones in FORMATOS.items():
        if extension in extensiones:
            return tipo
    return None


def buscar_libreoffice():
    for nombre in ("soffice", "libreoffice"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    lugares_comunes = [
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for lugar in lugares_comunes:
        if Path(lugar).exists():
            return lugar
    return None


def abrir_imagen(ruta):
    """Abre una foto ya derecha: el celular la guarda acostada con una nota (EXIF) que dice cómo girarla."""
    lector = QImageReader(str(ruta))
    lector.setAutoTransform(True)
    return lector.read()


def imagen_a_pdf(origen: Path, destino: Path):
    """Pone una imagen en una hoja tamaño carta/A4, centrada y sin deformarla."""
    imagen = abrir_imagen(origen)
    if imagen.isNull():
        raise RuntimeError("no pude abrir la imagen")
    pdf = QPdfWriter(str(destino))
    pdf.setPageSize(QPageSize(QPageSize.A4))
    horizontal = imagen.width() > imagen.height()
    pdf.setPageOrientation(QPageLayout.Landscape if horizontal else QPageLayout.Portrait)
    pdf.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Millimeter)
    pintor = QPainter(pdf)
    area = pintor.viewport()
    escala = min(area.width() / imagen.width(), area.height() / imagen.height())
    ancho, alto = imagen.width() * escala, imagen.height() * escala
    destino_rect = QRectF((area.width() - ancho) / 2, (area.height() - alto) / 2, ancho, alto)
    pintor.drawImage(destino_rect, imagen)
    pintor.end()


def unir_pdfs(pdfs, destino: Path):
    """Junta varios PDF en uno solo, en el orden de la lista."""
    try:
        from pypdf import PdfWriter
    except ImportError:
        raise RuntimeError("para unir PDF falta instalar pypdf: pip install pypdf")
    unido = PdfWriter()
    for pdf in pdfs:
        unido.append(str(pdf))
    with open(destino, "wb") as archivo:
        unido.write(archivo)
    registro.info("PDF unido (%d archivos)", len(pdfs))


def nombre_libre(ruta: Path, apartados=()) -> Path:
    """Si ya existe un archivo con ese nombre, agrega (2), (3)... para no borrar nada.
    apartados: nombres que ya repartimos aunque el archivo todavía no exista."""
    apartados = {str(a).casefold() for a in apartados}      # en Mac, «Informe.pdf» e «informe.pdf» también son el mismo archivo
    if not ruta.exists() and str(ruta).casefold() not in apartados:
        return ruta
    numero = 2
    while True:
        nueva = ruta.with_name(f"{ruta.stem} ({numero}){ruta.suffix}")
        if not nueva.exists() and str(nueva).casefold() not in apartados:
            return nueva
        numero += 1


# ---------- Herramientas para un PDF que ya existe (con pypdf y QtPdf) ----------
def leer_pdf(ruta, contrasena=""):
    """Abre un PDF con pypdf. Si tiene contraseña, intenta abrirlo con la que le des."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("falta instalar pypdf: pip install pypdf")
    lector = PdfReader(str(ruta))
    if lector.is_encrypted and not lector.decrypt(contrasena):
        raise RuntimeError("la contraseña no es correcta" if contrasena else "este PDF tiene contraseña")
    return lector


def info_pdf(ruta):
    """(número de páginas, ¿tiene contraseña?). Si no se puede leer: (0, False)."""
    try:
        from pypdf import PdfReader
        lector = PdfReader(str(ruta))
        if lector.is_encrypted:
            if not lector.decrypt(""):
                return 0, True
            return len(lector.pages), True
        return len(lector.pages), False
    except Exception:
        registro.exception("No pude leer %s", ruta)
        return 0, False


def leer_rangos(texto, total):
    """'1-3, 5' -> [0, 1, 2, 4] (las páginas empiezan en 0 para Python)."""
    paginas = []
    for parte in texto.replace(" ", "").split(","):
        if not parte:
            continue
        try:
            if "-" in parte:
                desde, hasta = (int(x) for x in parte.split("-", 1))
            else:
                desde = hasta = int(parte)
        except ValueError:
            raise RuntimeError(f"no entiendo '{parte}'. Escribe algo como 1-3, 5")
        if not (1 <= desde <= hasta <= total):
            raise RuntimeError(f"'{parte}' no existe: el PDF tiene {total} páginas")
        paginas.extend(range(desde - 1, hasta))
    if not paginas:
        raise RuntimeError("no escribiste ninguna página")
    return paginas


def dividir_pdf(ruta, rangos, carpeta, avanzar):
    """Sin rangos: cada página en un PDF aparte. Con rangos ('2-5'): un PDF solo con esas páginas."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    total = len(lector.pages)
    if not rangos.strip():
        carpeta_paginas = nombre_libre(carpeta / f"{ruta.stem} (páginas)")
        carpeta_paginas.mkdir()
        creados = []
        for numero, pagina in enumerate(lector.pages, start=1):
            avanzar(f"Página {numero}", numero, total)
            nuevo = PdfWriter()
            nuevo.add_page(pagina)
            destino = carpeta_paginas / f"{ruta.stem} - página {numero}.pdf"
            with open(destino, "wb") as archivo:
                nuevo.write(archivo)
            creados.append(destino)
        return creados, []
    paginas = leer_rangos(rangos, total)
    avanzar(ruta.name, 1, 1)
    nuevo = PdfWriter()
    for indice in paginas:
        nuevo.add_page(lector.pages[indice])
    destino = nombre_libre(carpeta / f"{ruta.stem} (páginas {rangos.strip()}).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def rotar_pdf(ruta, grados, carpeta, avanzar):
    """Gira páginas (90 = a la derecha, -90 = a la izquierda, 180 = de cabeza).
    grados puede ser un número (todas las páginas) o {página: grados} (solo esas, empiezan en 0)."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    nuevo = PdfWriter()
    for numero, pagina in enumerate(lector.pages, start=1):
        avanzar(f"Página {numero}", numero, len(lector.pages))
        angulo = grados.get(numero - 1, 0) if isinstance(grados, dict) else grados
        agregada = nuevo.add_page(pagina)
        if angulo % 360:
            agregada.rotate(angulo % 360)
    destino = nombre_libre(carpeta / f"{ruta.stem} (rotado).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def pdf_a_imagenes(ruta, carpeta, avanzar, puntos_por_pulgada=150):
    """Cada página se guarda como PNG (con fondo blanco) en una carpeta nueva."""
    try:
        from PySide6.QtPdf import QPdfDocument
    except ImportError:
        raise RuntimeError("falta el módulo QtPdf de PySide6")
    documento = QPdfDocument()
    documento.load(str(ruta))
    if documento.status() != QPdfDocument.Status.Ready or documento.pageCount() == 0:
        raise RuntimeError("no pude abrir el PDF. ¿Tiene contraseña?")
    carpeta_imagenes = nombre_libre(carpeta / f"{ruta.stem} (imágenes)")
    carpeta_imagenes.mkdir()
    creados = []
    escala = puntos_por_pulgada / 72                  # el tamaño de un PDF viene en "puntos" (72 por pulgada)
    for indice in range(documento.pageCount()):
        avanzar(f"Página {indice + 1}", indice + 1, documento.pageCount())
        tamano = documento.pagePointSize(indice)
        pixeles = QSize(int(tamano.width() * escala), int(tamano.height() * escala))
        pagina = documento.render(indice, pixeles)
        con_fondo = QImage(pixeles, QImage.Format_RGB32)
        con_fondo.fill(QColor("white"))
        pintor = QPainter(con_fondo)
        pintor.drawImage(0, 0, pagina)
        pintor.end()
        destino = carpeta_imagenes / f"{ruta.stem} - {indice + 1}.png"
        con_fondo.save(str(destino))
        creados.append(destino)
    documento.close()
    return creados, []


def cambiar_contrasena(ruta, contrasena, carpeta, avanzar):
    """Si el PDF no tiene contraseña, se la pone. Si la tiene, se la quita (con la contraseña correcta)."""
    from pypdf import PdfWriter
    avanzar(ruta.name, 1, 1)
    _, protegido = info_pdf(ruta)
    lector = leer_pdf(ruta, contrasena if protegido else "")
    nuevo = PdfWriter(clone_from=lector)
    if protegido:
        destino = nombre_libre(carpeta / f"{ruta.stem} (sin contraseña).pdf")
    else:
        try:
            nuevo.encrypt(user_password=contrasena, algorithm="AES-256")
        except Exception:                             # si falta la librería 'cryptography', usa uno más simple
            nuevo.encrypt(user_password=contrasena, algorithm="RC4-128")
        destino = nombre_libre(carpeta / f"{ruta.stem} (protegido).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


PROGRAMAS_OFFICE = {"word": "Word.Application", "powerpoint": "PowerPoint.Application", "excel": "Excel.Application"}
_office_revisado = {}

# Convertir MUCHOS archivos con UNA sola apertura de Word/PowerPoint/Excel (abrir Office tarda;
# antes se abría y cerraba por cada archivo). Recibe la lista en BROOH_LISTA: "origen|destino" por renglón,
# y escribe "OK<tab>n" o "ERROR<tab>n<tab>mensaje" al terminar cada archivo (así Brooh avisa el progreso).
PLANTILLA_LOTE_OFFICE = r"""
$ErrorActionPreference = 'Stop'
$lista = $env:BROOH_LISTA -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }
$app = New-Object -ComObject __PROGRAMA__
__PREPARAR__
try {
    $n = 0
    foreach ($linea in $lista) {
        $partes = $linea -split '\|'
        $origen = $partes[0]
        $destino = $partes[1]
        try {
__CONVERTIR__
            [Console]::Out.WriteLine("OK`t$n")
        } catch {
            [Console]::Out.WriteLine("ERROR`t$n`t" + $_.Exception.Message)
        }
        [Console]::Out.Flush()
        $n++
    }
} finally {
    $app.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
"""
PASOS_OFFICE = {     # (cómo preparar el programa, cómo convertir un archivo)
    "word": ("$app.Visible = $false\n$app.DisplayAlerts = 0",
            "            $doc = $app.Documents.Open($origen, $false, $true, $false)\n"
            "            $doc.ExportAsFixedFormat($destino, 17)\n"
            "            $doc.Close(0)"),
    "powerpoint": ("$app.DisplayAlerts = 1",
                "            $pres = $app.Presentations.Open($origen, -1, 0, 0)\n"
                "            $pres.SaveAs($destino, 32)\n"
                "            $pres.Close()"),
    "excel": ("$app.Visible = $false\n$app.DisplayAlerts = $false",
            "            $libro = $app.Workbooks.Open($origen, 0, $true)\n"
            "            $libro.ExportAsFixedFormat(0, $destino)\n"
            "            $libro.Close($false)"),
}


def office_instalado(tipo):
    """¿Está instalado Word / PowerPoint / Excel? Se revisa una vez en el registro de Windows y se recuerda."""
    if sys.platform != "win32" or tipo not in PROGRAMAS_OFFICE:
        return False
    if tipo not in _office_revisado:
        try:
            import winreg
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, PROGRAMAS_OFFICE[tipo] + "\\CLSID"))
            _office_revisado[tipo] = True
        except OSError:
            _office_revisado[tipo] = False
        registro.info("¿%s instalado? %s", PROGRAMAS_OFFICE[tipo], _office_revisado[tipo])
    return _office_revisado[tipo]


def ejecutar_leyendo(comando, al_leer, segundos, variables=None):
    """Ejecuta un programa externo y va leyendo lo que el programa escribe renglón por renglón (para el progreso).
    Si tarda más de 'segundos', lo detiene: Brooh nunca se queda colgado."""
    registro.debug("Ejecutando (leyendo): %s", comando[0])
    errores = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    proceso = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=errores, text=True, encoding="utf-8",
                               errors="replace", env=variables, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    se_paso_del_tiempo = threading.Event()

    def detener():
        se_paso_del_tiempo.set()
        proceso.kill()
    reloj = threading.Timer(segundos, detener)
    reloj.start()
    try:
        for linea in proceso.stdout:
            al_leer(linea.rstrip("\r\n"))
        proceso.wait()
    finally:
        reloj.cancel()
    if se_paso_del_tiempo.is_set():
        raise RuntimeError(f"tardó más de {segundos} s. Cierra Office/LibreOffice y reintenta")
    if proceso.returncode != 0:
        errores.seek(0)
        detalle = errores.read().strip()
        registro.error("Falló %s:\n%s", comando[0], detalle)
        raise RuntimeError(detalle.splitlines()[-1] if detalle else f"código {proceso.returncode}")


def convertir_con_office(tipo, grupo, carpeta_para, al_convertir, errores):
    """Todos los archivos de un tipo con UNA sola apertura de Office. Devuelve los que salieron bien."""
    destinos = []
    for a in grupo:                             # dos «informe.docx» de carpetas distintas: informe.pdf e informe (2).pdf
        destinos.append(nombre_libre(carpeta_para(a) / f"{a.stem}.pdf", destinos))
    preparar, convertir = PASOS_OFFICE[tipo]
    script = (PLANTILLA_LOTE_OFFICE.replace("__PROGRAMA__", PROGRAMAS_OFFICE[tipo])
              .replace("__PREPARAR__", preparar).replace("__CONVERTIR__", convertir))
    lista = "\n".join(f"{a}|{d}" for a, d in zip(grupo, destinos))
    listos = set()

    def al_leer(linea):
        partes = linea.split("\t")
        if len(partes) >= 2 and partes[1].isdigit() and int(partes[1]) < len(grupo):
            archivo, destino = grupo[int(partes[1])], destinos[int(partes[1])]
            if partes[0] == "OK" and destino.exists():
                listos.add(archivo)
                al_convertir(archivo, destino)
            else:
                errores[archivo] = partes[2] if len(partes) > 2 else "Office no pudo"
    try:
        ejecutar_leyendo(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], al_leer,
                         30 + SEGUNDOS_MAXIMOS * len(grupo), dict(os.environ, BROOH_LISTA=lista))
    except RuntimeError as error:
        for archivo in grupo:
            errores.setdefault(archivo, str(error))
    return listos


# ---------- Convertidor INCLUIDO en Brooh (sin instalar nada) ----------
# Si no hay Office, LibreOffice ni Pages, Brooh convierte él solo: Word (.docx), Excel (.xlsx, .csv),
# PowerPoint (.pptx) y texto (.txt). Se ve más sencillo que con Office, pero siempre funciona.
CONVERTIBLES_INCLUIDOS = {".docx", ".txt", ".xlsx", ".csv", ".pptx"}
MARGEN_HOJA_MM = 18
FILAS_MAXIMAS = 3000                            # por hoja de Excel: con 12,000 filas tardaría más de un minuto


def _escribir_pdf_html(html, destino, base=None, horizontal=False):
    """Un HTML a PDF tamaño carta, con márgenes y páginas automáticas (QTextDocument + QPdfWriter)."""
    from PySide6.QtGui import QTextDocument
    from PySide6.QtCore import QMarginsF, QSizeF, QUrl
    pdf = QPdfWriter(str(destino))
    pdf.setPageSize(QPageSize(QPageSize.Letter))
    pdf.setPageOrientation(QPageLayout.Landscape if horizontal else QPageLayout.Portrait)
    pdf.setPageMargins(QMarginsF(MARGEN_HOJA_MM, MARGEN_HOJA_MM, MARGEN_HOJA_MM, MARGEN_HOJA_MM), QPageLayout.Millimeter)
    pdf.setResolution(96)
    documento = QTextDocument()
    documento.setDefaultFont(sin_ligaduras(QFont(FUENTE_UI, 10)))
    if base:
        documento.setBaseUrl(QUrl.fromLocalFile(str(base) + "/"))
    documento.setHtml(html)
    area = pdf.pageLayout().paintRectPixels(pdf.resolution())
    documento.setPageSize(QSizeF(area.width(), area.height()))
    documento.print_(pdf)


def _html_seguro(texto):
    import html as _html
    return _html.escape(str(texto))


def separador_csv(texto):
    """Lo que separa las columnas: Excel usa «;» en español y «,» en inglés. Se ve en la primera línea que tenga alguno."""
    for linea in re.sub(r'"[^"]*"', "", texto[:5000]).splitlines():     # lo que va entre comillas no separa
        separador = max(";\t,", key=linea.count)
        if separador in linea:
            return separador
    return ","


def convertir_incluido(archivo, destino):
    """Convierte con lo que trae Brooh. Lanza un error con un mensaje claro si no se puede."""
    extension = archivo.suffix.lower()
    if extension == ".txt":
        texto = leer_texto(archivo)
        _escribir_pdf_html(f"<pre style='font-family:{FUENTE_UI};white-space:pre-wrap'>{_html_seguro(texto)}</pre>", destino)
    elif extension == ".docx":
        _docx_a_pdf(archivo, destino)
    elif extension in (".xlsx", ".csv"):
        hojas = []
        if extension == ".csv":
            import csv
            import io
            texto = leer_texto(archivo)
            hojas.append((archivo.stem, list(csv.reader(io.StringIO(texto), delimiter=separador_csv(texto)))))
        else:
            import openpyxl
            libro = openpyxl.load_workbook(archivo, data_only=True, read_only=True)
            for hoja in libro.worksheets:
                filas = [["" if v is None else v for v in fila] for fila in hoja.iter_rows(values_only=True)]
                while filas and not any(str(v).strip() for v in filas[-1]):
                    filas.pop()
                titulo = hoja.title
                if len(filas) > FILAS_MAXIMAS:
                    titulo += f": solo las primeras {FILAS_MAXIMAS:,} filas de {len(filas):,}"
                hojas.append((titulo, filas[:FILAS_MAXIMAS]))
        columnas = max((len(f) for _, filas in hojas for f in filas), default=0)
        partes = ["<style>table{border-collapse:collapse;font-size:9pt} td{border:1px solid #bbb;padding:3px 5px}"
                  "h2{font-size:13pt}</style>"]
        for nombre, filas in hojas:
            partes.append(f"<h2>{_html_seguro(nombre)}</h2><table>")
            for fila in filas:
                partes.append("<tr>" + "".join(f"<td>{_html_seguro(v)}</td>" for v in fila) + "</tr>")
            partes.append("</table><br>")
        _escribir_pdf_html("".join(partes), destino, horizontal=columnas > 7)
    elif extension == ".pptx":
        _pptx_a_pdf(archivo, destino)
    else:
        raise RuntimeError(f"Brooh no puede abrir {extension} solo: guárdalo como "
                           f"{ {'.doc': '.docx', '.ppt': '.pptx', '.xls': '.xlsx'}.get(extension, '.docx') } o instala LibreOffice")


def _docx_a_pdf(archivo, destino):
    import mammoth
    with tempfile.TemporaryDirectory(prefix="brooh_docx_", ignore_cleanup_errors=True) as carpeta:    # se borra sola
        contador = [0]

        def guardar_imagen(imagen):                      # las imágenes del Word van a archivos al lado
            contador[0] += 1
            nombre = f"imagen{contador[0]}.{(imagen.content_type or 'image/png').split('/')[-1]}"
            with imagen.open() as datos:
                Path(carpeta, nombre).write_bytes(datos.read())
            return {"src": nombre}
        with open(archivo, "rb") as datos:
            resultado = mammoth.convert_to_html(
                datos, convert_image=mammoth.images.img_element(guardar_imagen),
                style_map="p[style-name='Title'] => h1.titulo:fresh\np[style-name='Subtitle'] => h2:fresh\n"
                          "p[style-name='Título'] => h1.titulo:fresh\np[style-name='Subtítulo'] => h2:fresh")
        estilo = ("<style>body{font-size:11pt;line-height:1.35} h1.titulo{font-size:26pt} h1{font-size:20pt} h2{font-size:16pt} h3{font-size:13pt}"
                  "table{border-collapse:collapse} td,th{border:1px solid #999;padding:4px} img{max-width:100%}</style>")
        _escribir_pdf_html(estilo + resultado.value, destino, base=carpeta)


def _pptx_a_pdf(archivo, destino):
    """Cada diapositiva a una hoja: fondos de color, imágenes y textos en su lugar (versión sencilla)."""
    from pptx import Presentation
    from pptx.util import Emu
    presentacion = Presentation(str(archivo))
    ancho_emu, alto_emu = presentacion.slide_width or Emu(9144000), presentacion.slide_height or Emu(5143500)
    pdf = QPdfWriter(str(destino))
    pdf.setPageSize(QPageSize(QSizeF(ancho_emu / 36000, alto_emu / 36000), QPageSize.Millimeter))
    pdf.setPageMargins(QMarginsF(0, 0, 0, 0))
    pdf.setResolution(96)
    pintor = QPainter(pdf)
    escala = pdf.width() / ancho_emu
    for numero, diapositiva in enumerate(presentacion.slides):
        if numero:
            pdf.newPage()
        pintor.fillRect(QRectF(0, 0, pdf.width(), pdf.height()), QColor(255, 255, 255))
        for figura in diapositiva.shapes:
            if figura.left is None or figura.width is None:
                continue
            caja = QRectF(figura.left * escala, figura.top * escala, figura.width * escala, figura.height * escala)
            try:
                relleno = figura.fill
                if relleno.type == 1 and relleno.fore_color and relleno.fore_color.type is not None:   # color sólido
                    pintor.fillRect(caja, QColor("#" + str(relleno.fore_color.rgb)))
            except Exception:
                pass
            if figura.shape_type == 13:                      # imagen
                try:
                    imagen = QImage.fromData(figura.image.blob)
                    if not imagen.isNull():
                        pintor.drawImage(caja, imagen)
                except Exception:
                    pass
            if getattr(figura, "has_text_frame", False) and figura.text_frame.text.strip():
                y = caja.top() + 4
                es_titulo = False
                try:                                         # los títulos heredan su tamaño del diseño: 36 pt
                    es_titulo = figura.is_placeholder and int(figura.placeholder_format.type) in (1, 3)
                except Exception:
                    pass
                for parrafo in figura.text_frame.paragraphs:
                    texto = "".join(r.text for r in parrafo.runs) or parrafo.text
                    if not texto.strip():
                        y += 8
                        continue
                    tamano = next((r.font.size.pt for r in parrafo.runs if r.font.size), 36 if es_titulo else 20)
                    fuente = sin_ligaduras(QFont(FUENTE_UI))
                    fuente.setPixelSize(max(8, int(tamano * 12700 * escala)))   # 1 punto = 12700 EMU
                    fuente.setBold(any(r.font.bold for r in parrafo.runs))
                    pintor.setFont(fuente)
                    color = QColor(30, 30, 30)
                    try:
                        if parrafo.runs and parrafo.runs[0].font.color and parrafo.runs[0].font.color.rgb:
                            color = QColor("#" + str(parrafo.runs[0].font.color.rgb))
                    except Exception:
                        pass
                    pintor.setPen(color)
                    linea = QRectF(caja.left() + 6, y, caja.width() - 12, caja.bottom() - y)
                    usado = pintor.boundingRect(linea, Qt.TextWordWrap | Qt.AlignLeft, texto)
                    pintor.drawText(linea, Qt.TextWordWrap | Qt.AlignLeft, texto)
                    y += usado.height() + 4
                    if y > caja.bottom():
                        break
    pintor.end()


APPS_APPLE = {"word": "Pages", "powerpoint": "Keynote", "excel": "Numbers"}   # Mac: Word->Pages, etc.


def app_apple_instalada(tipo):
    """¿Esta Mac tiene Pages / Keynote / Numbers? (vienen gratis con la Mac o en el App Store)"""
    app = APPS_APPLE.get(tipo)
    return bool(app) and any(Path(base, f"{app}.app").exists() for base in ("/Applications", str(Path.home() / "Applications")))


def convertir_con_apps_apple(tipo, grupo, carpeta_para, al_convertir, errores):
    """Mac sin LibreOffice: Pages, Keynote o Numbers abren el archivo y lo exportan a PDF (con AppleScript).
    La primera vez macOS pide permiso para que Brooh controle esa app: hay que tocar «Permitir»."""
    app = APPS_APPLE[tipo]
    listos = set()
    for archivo in grupo:
        temporal = Path(tempfile.mkdtemp(prefix="brooh_apple_")) / f"{archivo.stem}.pdf"
        script = (f'tell application "{aps(app)}"\n'
                  f'  set documento to open (POSIX file "{aps(archivo)}")\n'
                  f'  export documento to (POSIX file "{aps(temporal)}") as PDF\n'
                  f'  close documento saving no\n'
                  f'end tell')
        try:
            salida = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=180)
            if temporal.exists():
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                shutil.move(str(temporal), str(destino))
                listos.add(archivo)
                al_convertir(archivo, destino)
            else:
                errores[archivo] = f"{app} no pudo convertirlo"
                registro.warning("%s no convirtió %s: %s", app, archivo, salida.stderr.strip())
        except Exception as error:
            errores[archivo] = f"{app} no pudo convertirlo"
            registro.exception("Error con %s al convertir %s: %s", app, archivo, error)
        finally:
            shutil.rmtree(temporal.parent, ignore_errors=True)
    return listos


def convertir_con_libreoffice(libreoffice, grupo, carpeta_para, al_convertir, errores):
    """Todos los documentos con UNA sola apertura de LibreOffice. Devuelve los que salieron bien."""
    listos = set()
    lotes = []                                  # dos archivos con el mismo nombre no pueden ir en el mismo lote
    for archivo in grupo:
        for lote in lotes:
            if all(a.stem.lower() != archivo.stem.lower() for a in lote):
                lote.append(archivo)
                break
        else:
            lotes.append([archivo])
    perfil = (Path(tempfile.gettempdir()) / "brooh_libreoffice").as_uri()
    for lote in lotes:
        temporal = Path(tempfile.mkdtemp(prefix="brooh_lo_"))

        def recoger(archivo):
            hecho = temporal / f"{archivo.stem}.pdf"
            if archivo not in listos and hecho.exists():
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                shutil.move(str(hecho), str(destino))
                listos.add(archivo)
                al_convertir(archivo, destino)

        def al_leer(linea):                     # LibreOffice escribe "convert a.docx -> a.pdf using filter..."
            if linea.startswith("convert "):
                for archivo in lote:
                    if archivo.name in linea:
                        recoger(archivo)
        try:
            ejecutar_leyendo([libreoffice, f"-env:UserInstallation={perfil}", "--headless", "--convert-to", "pdf",
                              "--outdir", str(temporal)] + [str(a) for a in lote], al_leer, 30 + SEGUNDOS_MAXIMOS * len(lote))
        except RuntimeError as error:
            for archivo in lote:
                errores.setdefault(archivo, str(error))
        for archivo in lote:                    # por si algún renglón no se leyó bien
            recoger(archivo)
            if archivo not in listos:
                errores.setdefault(archivo, "LibreOffice no pudo convertirlo")
        shutil.rmtree(temporal, ignore_errors=True)
    return listos


def convertir_varios(archivos, carpeta_destino, unir, ya_convertidos=None, mapa=None, avanzar=lambda *datos: None):
    """Convierte varios archivos a PDF (y si unir=True, los junta en uno, en ese orden). Devuelve (creados, errores).
    Rápido: abre Office (o LibreOffice) UNA sola vez para todos los documentos, no una vez por archivo.
    Si tienes Microsoft Office lo usa primero (el PDF queda igual a como lo ves en Word); si no, LibreOffice.
    ya_convertidos = {archivo: pdf} que ya se hicieron (la vista previa): esos solo se copian, al instante.
    mapa = un diccionario que se llena con {archivo: pdf creado} (para saber qué salió de qué)."""
    total = len(archivos)
    temporal = Path(tempfile.mkdtemp(prefix="brooh_")) if unir else None
    resultado, problemas, hechos = {}, {}, [0]

    def carpeta_para(archivo):
        return temporal if unir else (carpeta_destino or archivo.parent)

    def al_convertir(archivo, pdf):
        resultado[archivo] = pdf
        hechos[0] += 1
        siguiente = archivos[min(hechos[0], total - 1)].name
        avanzar(siguiente, hechos[0] + 1, total)          # numero - 1 = cuántos van listos
        registro.info("Convertido: %s", archivo.suffix)

    avanzar(archivos[0].name, 1, total)
    documentos = []
    for archivo in archivos:
        tipo = tipo_de_archivo(archivo)
        if tipo == "pdf":
            if unir:
                al_convertir(archivo, archivo)
            else:
                problemas[archivo] = "ya es PDF"
        elif tipo == "imagen":
            try:
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                imagen_a_pdf(archivo, destino)
                al_convertir(archivo, destino)
            except Exception as error:
                problemas[archivo] = str(error)
                registro.exception("No pude convertir la imagen %s", archivo)
        elif tipo is None:
            problemas[archivo] = "formato no soportado"
        elif ya_convertidos and archivo in ya_convertidos and Path(ya_convertidos[archivo]).exists():
            hecho = Path(ya_convertidos[archivo])            # ya lo tenemos de la vista previa: solo copiarlo
            if unir:
                al_convertir(archivo, hecho)
            else:
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                shutil.copy2(hecho, destino)
                al_convertir(archivo, destino)
        else:
            documentos.append(archivo)

    pendientes = list(documentos)
    if pendientes and sys.platform == "win32":
        for tipo in ("word", "excel", "powerpoint"):
            grupo = [a for a in pendientes if tipo_de_archivo(a) == tipo]
            if grupo and office_instalado(tipo):
                listos = convertir_con_office(tipo, grupo, carpeta_para, al_convertir, problemas)
                pendientes = [a for a in pendientes if a not in listos]
    if pendientes:
        libreoffice = buscar_libreoffice()
        if libreoffice:
            for archivo in pendientes:
                problemas.pop(archivo, None)              # le damos otra oportunidad con LibreOffice
            listos = convertir_con_libreoffice(libreoffice, pendientes, carpeta_para, al_convertir, problemas)
            pendientes = [a for a in pendientes if a not in listos]
        if pendientes and ES_MAC:                          # Mac: Pages, Keynote o Numbers (sin instalar nada)
            for tipo in ("word", "powerpoint", "excel"):
                grupo = [a for a in pendientes if tipo_de_archivo(a) == tipo]
                if grupo and app_apple_instalada(tipo):
                    for archivo in grupo:
                        problemas.pop(archivo, None)
                    listos = convertir_con_apps_apple(tipo, grupo, carpeta_para, al_convertir, problemas)
                    pendientes = [a for a in pendientes if a not in listos]
        for archivo in list(pendientes):                    # último recurso: el convertidor que trae Brooh
            if archivo.suffix.lower() not in CONVERTIBLES_INCLUIDOS:
                continue
            try:
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                convertir_incluido(archivo, destino)
                problemas.pop(archivo, None)
                pendientes.remove(archivo)
                al_convertir(archivo, destino)
            except Exception as error:
                registro.exception("Convertidor incluido: %s", archivo)
                problemas[archivo] = f"no pude convertirlo: {error}"
        for archivo in pendientes:
            extension = archivo.suffix.lower()
            nuevo = {".doc": ".docx", ".ppt": ".pptx", ".xls": ".xlsx"}.get(extension)
            if nuevo:
                problemas.setdefault(archivo, f"guárdalo como {nuevo} y suéltalo otra vez")
            else:
                problemas.setdefault(archivo, f"Brooh todavía no convierte {extension}")

    if mapa is not None:
        mapa.update(resultado)
    errores = [f"{a.name}: {problemas[a]}" for a in archivos if a in problemas and a not in resultado]
    for texto in errores:
        registro.warning("No pude convertir %s", texto)
    creados = []
    if unir:
        en_orden = [resultado[a] for a in archivos if a in resultado]
        if en_orden:
            destino = nombre_libre((carpeta_destino or archivos[0].parent) / f"{archivos[0].stem} (unido).pdf")
            try:
                unir_pdfs(en_orden, destino)
                creados.append(destino)
            except Exception as error:
                errores.append(f"Unir: {error}")
                registro.exception("No pude unir los PDF")
        shutil.rmtree(temporal, ignore_errors=True)
    else:
        creados = [resultado[a] for a in archivos if a in resultado]
    return creados, errores


CARPETA_VISTAS = Path(tempfile.gettempdir()) / "brooh_vistas"   # PDF temporales para la vista previa
TIPOS_CON_VISTA = ("word", "excel", "powerpoint")                  # los que hay que convertir para poder verlos
_VISTAS_PREVIAS = {}       # (ruta, fecha de cambio) -> PDF temporal, o None si no se pudo
_HILOS_VIVOS = []          # hilos de vista previa que siguen trabajando aunque cierres la ventanilla


def clave_vista(ruta):
    """Si cambias el archivo, cambia su fecha y se vuelve a preparar la vista previa."""
    try:
        return str(ruta), ruta.stat().st_mtime_ns
    except OSError:
        return str(ruta), 0


def preparar_vistas(archivos, claves, avanzar):
    """Convierte los documentos 'en secreto' a una carpeta temporal para enseñar cómo se ven de verdad.
    Al darle Convertir, esos PDF ya hechos solo se copian (por eso después es instantáneo)."""
    if not getattr(preparar_vistas, "carpeta_limpia", False):      # lo de sesiones pasadas ya no sirve
        shutil.rmtree(CARPETA_VISTAS, ignore_errors=True)
        preparar_vistas.carpeta_limpia = True
    CARPETA_VISTAS.mkdir(parents=True, exist_ok=True)
    mapa = {}
    try:
        creados, errores = convertir_varios(archivos, CARPETA_VISTAS, False, mapa=mapa, avanzar=avanzar)
    finally:
        for archivo in archivos:
            _VISTAS_PREVIAS[claves[archivo]] = mapa.get(archivo)
    return creados, errores


def texto_de_paginas(indices):
    """{0, 1, 2, 4} -> '1-3, 5'  (por dentro las páginas empiezan en 0; para la gente, en 1)"""
    numeros, partes, inicio = sorted(n + 1 for n in indices), [], None
    for k, n in enumerate(numeros):
        if inicio is None:
            inicio = n
        if k == len(numeros) - 1 or numeros[k + 1] != n + 1:
            partes.append(str(inicio) if inicio == n else f"{inicio}-{n}")
            inicio = None
    return ", ".join(partes)


def tamano_legible(bytes_):
    """2_400_000 -> '2.3 MB'"""
    for unidad in ("bytes", "KB", "MB", "GB"):
        if bytes_ < 1024 or unidad == "GB":
            return f"{bytes_:.0f} {unidad}" if unidad == "bytes" else f"{bytes_:.1f} {unidad}"
        bytes_ /= 1024


def quitar_paginas(ruta, quitar, carpeta, avanzar):
    """Un PDF nuevo SIN las páginas de 'quitar' (empiezan en 0)."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    nuevo = PdfWriter()
    for numero, pagina in enumerate(lector.pages, start=1):
        avanzar(f"Página {numero}", numero, len(lector.pages))
        if numero - 1 not in quitar:
            nuevo.add_page(pagina)
    destino = nombre_libre(carpeta / f"{ruta.stem} (sin páginas {texto_de_paginas(quitar)}).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def ordenar_paginas(ruta, orden, carpeta, avanzar):
    """Un PDF nuevo con las páginas en otro orden. orden = [2, 0, 1] -> la 3ª primero, luego la 1ª y la 2ª."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    nuevo = PdfWriter()
    for numero, indice in enumerate(orden, start=1):
        avanzar(f"Página {indice + 1}", numero, len(orden))
        nuevo.add_page(lector.pages[indice])
    destino = nombre_libre(carpeta / f"{ruta.stem} (ordenado).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def firmar_pdf(ruta, imagen_firma, pagina, lugar, carpeta, avanzar):
    """Pone la firma (una imagen PNG con fondo transparente) en una página.
    lugar = (x, y, ancho, alto) de 0 a 1, medido desde la esquina de arriba a la izquierda de la página."""
    from pypdf import PdfReader, PdfWriter, Transformation
    avanzar(f"Página {pagina + 1}", 1, 1)
    nuevo = PdfWriter(clone_from=leer_pdf(ruta))
    hoja = nuevo.pages[pagina]
    if hoja.rotation:                                 # página girada: primero se "endereza" por dentro
        hoja.transfer_rotation_to_content()
    caja = hoja.cropbox
    ancho, alto = float(caja.width), float(caja.height)
    temporal = Path(tempfile.mkdtemp(prefix="brooh_firma_"))
    try:
        capa = temporal / "firma.pdf"                 # una hoja transparente del mismo tamaño, solo con la firma
        escritor = QPdfWriter(str(capa))
        escritor.setResolution(72)                    # 1 unidad = 1 punto del PDF
        escritor.setPageSize(QPageSize(QSizeF(ancho, alto), QPageSize.Unit.Point))
        escritor.setPageMargins(QMarginsF(0, 0, 0, 0))
        pintor = QPainter(escritor)
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        x, y, w, h = lugar
        pintor.drawImage(QRectF(x * ancho, y * alto, w * ancho, h * alto), QImage(str(imagen_firma)))
        pintor.end()
        hoja.merge_transformed_page(PdfReader(str(capa)).pages[0],
                                    Transformation().translate(float(caja.left), float(caja.bottom)))
        destino = nombre_libre(carpeta / f"{ruta.stem} (firmado).pdf")
        with open(destino, "wb") as archivo:
            nuevo.write(archivo)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)
    return [destino], []


def quitar_fondo_blanco(imagen, lado_maximo=900):
    """Para firmas pegadas o escaneadas: lo blanco se vuelve transparente y se recorta lo que sobra."""
    if max(imagen.width(), imagen.height()) > lado_maximo:
        imagen = imagen.scaled(lado_maximo, lado_maximo, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    imagen = imagen.convertToFormat(QImage.Format_ARGB32)
    ancho, alto = imagen.width(), imagen.height()
    datos = imagen.bits()                              # bytes: azul, verde, rojo, alfa por cada punto
    izquierda, arriba, derecha, abajo = ancho, alto, -1, -1
    for y in range(alto):
        fila = y * imagen.bytesPerLine()
        for x in range(ancho):
            i = fila + x * 4
            claro = min(datos[i], datos[i + 1], datos[i + 2])
            if claro > 215 or datos[i + 3] < 20:
                datos[i] = datos[i + 1] = datos[i + 2] = datos[i + 3] = 0
            else:
                if claro > 170:                       # orillas suaves
                    datos[i + 3] = datos[i + 3] * (215 - claro) // 45
                izquierda, arriba = min(izquierda, x), min(arriba, y)
                derecha, abajo = max(derecha, x), max(abajo, y)
    if derecha < 0:
        return None                                    # era todo blanco
    return imagen.copy(izquierda, arriba, derecha - izquierda + 1, abajo - arriba + 1)


NIVELES_LIGERO = {          # nivel: (calidad de las fotos 1-100, lado máximo de las fotos en px) - None = no tocar fotos
    "poco": (None, None),
    "equilibrado": (70, 2000),
    "maximo": (45, 1300),
}


def aligerar_pdf(ruta, nivel, carpeta, avanzar):
    """Hace el PDF más ligero (para mandarlo por correo o WhatsApp): comprime el texto, quita lo repetido
    y, según el nivel, baja un poco la calidad de las fotos. Si no se pudo reducir, no deja archivo nuevo."""
    from pypdf import PdfWriter
    nuevo = PdfWriter(clone_from=leer_pdf(ruta))
    calidad, lado_maximo = NIVELES_LIGERO[nivel]
    total = len(nuevo.pages)
    for numero, pagina in enumerate(nuevo.pages, start=1):
        avanzar(f"Página {numero}", numero, total)
        if calidad:
            for imagen in pagina.images:
                try:
                    foto = imagen.image                   # necesita Pillow
                    if foto is None or foto.mode not in ("RGB", "L") or min(foto.size) < 120:
                        continue
                    if max(foto.size) > lado_maximo:
                        foto = foto.copy()
                        foto.thumbnail((lado_maximo, lado_maximo))
                    imagen.replace(foto, quality=calidad)
                except Exception as error:
                    registro.debug("No pude aligerar una imagen de la página %d: %s", numero, error)
        try:
            pagina.compress_content_streams(level=9)
        except Exception as error:
            registro.debug("No pude comprimir la página %d: %s", numero, error)
    try:
        nuevo.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    except Exception as error:
        registro.debug("compress_identical_objects: %s", error)
    destino = nombre_libre(carpeta / f"{ruta.stem} (ligero).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    antes, despues = ruta.stat().st_size, destino.stat().st_size
    registro.info("Más ligero: %s -> %s", tamano_legible(antes), tamano_legible(despues))
    if despues >= antes * 0.97:
        destino.unlink()                              # es nuestro archivo nuevo, no el tuyo
        return [], [f"ya estaba ligero, {tamano_legible(antes)}: no se pudo reducir más"]
    return [destino], []


class HiloTrabajo(QThread):
    """Hace un trabajo largo en segundo plano para que Brooh no se congele.
    'funcion' recibe sus argumentos + avanzar=..., y devuelve (archivos creados, errores)."""
    avanzo = Signal(str, int, int)       # qué está haciendo, número actual, total
    termino = Signal(list, list)         # archivos creados, errores

    def __init__(self, funcion, *argumentos):
        super().__init__()
        self.funcion = funcion
        self.argumentos = argumentos

    def run(self):
        nombre = self.funcion.__name__
        registro.info("Empieza: %s", nombre)
        try:
            creados, errores = self.funcion(*self.argumentos, avanzar=self.avanzo.emit)
        except RuntimeError as error:
            creados, errores = [], [str(error)]
            registro.warning("%s: %s", nombre, error)
        except Exception as error:
            creados, errores = [], [f"error inesperado: {error}"]
            registro.exception("Falló %s", nombre)
        self.termino.emit(creados, errores)
