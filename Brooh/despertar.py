"""Cómo despierta Brooh en cada apariencia: el movimiento de su pantalla, según de qué está hecha.
(Parte de Brooh; ver docs/arquitectura.md → «Despertar».)

Mientras se abre, la pantalla es una Foto que se arma con los gestos de su material: se enciende como una tele, crece como una
gota, se desdobla o baja por bloques. Al dormirse hace lo mismo al revés. 'a' es la apertura: 0 = dormido, 1 = despierto.
Las medidas van a lo largo de la orilla (ver salidas.py), así sirve igual arriba y en los costados."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from salidas import ORO, PLATA, BLANCO, arco, brillante, lineal, linea, pasa, polvo, raya, redonda, tinte, tono, tramo, tres
registrar_tema(globals())          # recibe MATERIAL_ACTUAL cuando cambias de estilo

ARMADA = 0.985                     # desde aquí ya no se mueve: se dibuja viva
CUERPO = 0.02, 0.72                # la parte de la apertura en que se arma; después se encienden los botones
DORMIDO = 104, 40                  # lo que ocupa dormido, arriba
HOJAS, PLACAS, COLUMNAS = 5, 3, 3  # Relieve y Analógico, de cada lado; Abismo, de cada lado; Ruinas, en total


def _giro(i, a):
    """Cuánto le falta a una hoja para quedar de frente."""
    return (1 - (tramo(a, 0.1, 1) if MATERIAL_ACTUAL == "tela" else tramo(a, 0.12 + i * 0.11, 0.5 + i * 0.11))) * math.pi / 2


def _placa(i, a):
    return tramo(a, 0.1 + i * 0.16, 0.6 + i * 0.2)


def medida(a, ancho=PANTALLA_ANCHO, alto=PANTALLA_ALTO):
    """(a lo largo, hacia adentro) de lo que ya se ve de la pantalla."""
    m, a = MATERIAL_ACTUAL, lineal(a, *CUERPO)
    if m == "laca":                                      # la línea de luz crece y después se abre
        return mezclar(70, ancho, tramo(a, 0, 0.5)), mezclar(5, alto, tramo(a, 0.42, 1))
    if m == "vidrio":                                    # la gota cuelga y se estira
        return mezclar(48, ancho, tramo(a, 0.18, 1)), mezclar(42, alto, tramo(a, 0, 0.8))
    if m in ("relieve", "tela"):
        return ancho * max(0.12, sum(math.cos(_giro(i, a)) for i in range(HOJAS)) / HOJAS), mezclar(44, alto, tramo(a, 0, 0.55))
    if m == "abismo":
        return ancho * max(i * _placa(i, a) + 1 for i in range(PLACAS)) / PLACAS, mezclar(50, alto, tramo(a, 0, 0.6))
    return mezclar(ancho / COLUMNAS, ancho, tramo(a, 0.12, 0.6)), max(42.0, alto * tres(lineal(a, 0, 0.76)))


def pintar_abrirse(p, a, foto, pantalla):
    """foto: su pantalla vacía, con su sombra. pantalla: dónde queda."""
    m, a, x = MATERIAL_ACTUAL, lineal(a, *CUERPO), pantalla.center().x()
    ancho, alto = pantalla.width(), pantalla.height()
    if a >= 1:
        foto.pinta(p)
        return
    p.save()
    if m == "laca":
        w, h = tramo(a, 0, 0.5), tramo(a, 0.42, 1)
        zx, zy, y = mezclar(70, ancho, w) / ancho, mezclar(5, alto, h) / alto, mezclar(20, 0, h)
        tinte(p, foto.pinta(p, x - (x - foto.x) * zx, y + foto.y * zy, foto.w * zx, foto.h * zy), PLATA, 0.9 * (1 - h))
        raya(p, x - ancho * zx / 2 + 4, x + ancho * zx / 2 - 4, y + alto * zy / 2, w * (1 - tramo(a, 0.5, 0.8)), 2.4)
    elif m == "vidrio":
        w, h = mezclar(48, ancho, pasa(tramo(a, 0.18, 1))), mezclar(42, alto, pasa(tramo(a, 0, 0.8)))
        forma, antes = redonda(x - w / 2, -40, w, h + 40, mezclar(21, 30, a)), p.opacity()
        p.setOpacity(antes * tramo(a, 0.7, 1))           # su sombra llega cuando ya casi tiene su forma
        foto.pinta(p)
        p.setOpacity(antes)
        p.save()
        p.setClipPath(forma, Qt.IntersectClip)
        foto.pinta(p)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(tono("#dcebff", 0.8 * arco(a)), 2.4))
        p.drawPath(forma)
    elif m in ("relieve", "tela"):
        acordeon, h = m == "tela", mezclar(44, alto, tramo(a, 0, 0.55)) / alto
        for lado, mitad in ((-1, foto.corte(foto.x, x)), (1, foto.corte(x, foto.x + foto.w))):
            junta = x
            for i, hoja in enumerate(mitad.partes(HOJAS, al_reves=lado < 0)):
                o = _giro(i, a)
                w = hoja.w * math.cos(o)
                if w < 0.2:
                    continue
                sube = (9 if i % 2 else -9) * math.sin(o) if acordeon else 0
                p.save()
                p.setTransform(QTransform(1, sube / w, 0, 1, junta - w if lado < 0 else junta, foto.y * h - sube / 2), True)
                caja = hoja.pinta(p, 0, 0, w + 0.4, foto.h * h)
                tinte(p, caja, *(("#ffdcb4", 0.16 * math.sin(o)) if acordeon and i % 2 else ("#000000", 0.7 * math.sin(o))))
                p.restore()
                junta += lado * w
    elif m == "abismo":
        h, placa = mezclar(50, alto, tramo(a, 0, 0.6)) / alto, ancho / 2 / PLACAS
        for i in range(PLACAS - 1, -1, -1):                       # la de afuera sale de debajo de las otras
            for lado in (-1, 1):
                q = pasa(_placa(i, a))
                fin = x + lado * (placa * (i + 1) if i < PLACAS - 1 else foto.w / 2)          # la última lleva la sombra
                pedazo = foto.corte(min(fin, x + lado * placa * i), max(fin, x + lado * placa * i))
                caja = pedazo.pinta(p, pedazo.x - lado * placa * i * (1 - q), foto.y * h, h=foto.h * h)
                tinte(p, caja, "#04091e", 0.6 * (1 - q))
                if i and q < 0.99:
                    borde = caja.right() if lado < 0 else caja.left()
                    brillante(p, linea((borde, 6), (borde, alto * h - 6)), "#e6f3ff", arco(q), 1.4, 9)
    else:
        for j, i in enumerate((1, 0, 2)):                         # primero el bloque de en medio
            q, columna = lineal(a, j * 0.12, 0.76 + j * 0.12), ancho / COLUMNAS
            de, hasta = pantalla.left() + i * columna, pantalla.left() + (i + 1) * columna
            pedazo = foto.corte(foto.x if i == 0 else de, foto.x + foto.w if i == 2 else hasta)
            baja = -foto.h * (1 - tres(q))
            pedazo.pinta(p, y=foto.y + baja)
            if 0 < q < 1:
                if i < 2:
                    brillante(p, linea((hasta - 1, baja), (hasta + 3, baja + alto * 0.35), (hasta - 3, baja + alto * 0.7), (hasta, baja + alto - 8)),
                              ORO, arco(q), 1.8, 9)
                polvo(p, de + 8, hasta - 8, baja + alto - 6, lineal(a, j * 0.12, 1), 10, j * 13)
    p.restore()
