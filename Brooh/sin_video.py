"""Quita de lo que oyó el micrófono lo que sonaba en las bocinas: un video, música o la propia voz de Brooh.

Brooh sabe qué sonó, pero no cómo llegó: rebota en el cuarto y llega un poco tarde. Eso se calcula para cada tono con los
últimos segundos, y se resta. Lo que queda eres tú. Medido con voces de prueba, con el video tan fuerte como la persona:
sin restar escribía mal el 96 % de las palabras; restando, el 5 %.
"""
import numpy

PASO, VENTANA = 256, 512             # 16 y 32 ms a 16 kHz
TOMAS, ANTES = 12, 2                 # cuántos pasos hacia atrás busca el eco (unas dos décimas de segundo) y cuántos adelante
SUENA = 0.001                        # más bajito que esto en las bocinas no estorba
CURVA = numpy.sqrt(numpy.hanning(VENTANA + 1)[:VENTANA]).astype(numpy.float32)


def _tonos(datos):
    datos = numpy.concatenate([numpy.zeros(PASO, numpy.float32), datos, numpy.zeros(VENTANA, numpy.float32)])
    return numpy.fft.rfft(numpy.lib.stride_tricks.sliding_window_view(datos, VENTANA)[::PASO] * CURVA, axis=1).astype(numpy.complex64)


def _sonido(tonos, largo):
    trozos = numpy.fft.irfft(tonos, VENTANA, axis=1) * CURVA
    junto = numpy.zeros((len(trozos) + 1) * PASO)
    junto[:-PASO] += trozos[:, :PASO].reshape(-1)                 # cada trozo se encima a la mitad con el que sigue
    junto[PASO:] += trozos[:, PASO:].reshape(-1)
    return junto[PASO:PASO + largo].astype(numpy.float32)


def _tarda(oyo, sono):
    """Cuántas muestras tarda en llegar al micrófono lo que suena: hasta medio segundo con unas bocinas inalámbricas.
    Puede salir negativo: Windows a veces anota lo que suena con la hora en que apenas va a sonar."""
    n = 1 << (len(oyo) + len(sono)).bit_length()
    cruce = numpy.fft.rfft(oyo, n) * numpy.conj(numpy.fft.rfft(sono, n))
    pico = numpy.abs(numpy.fft.irfft(cruce / (numpy.abs(cruce) + 1e-9 * numpy.abs(cruce).max() + 1e-12), n))
    return int(numpy.argmax(numpy.concatenate([pico[-6400:], pico[:8000]]))) - 6400


def quitar_lo_que_suena(oyo, sono):
    """oyo: el micrófono. sono: las bocinas en ese mismo rato, igual de largo. Mejor si traen unos segundos de antes: ahí aprende."""
    largo = min(len(oyo), len(sono))
    if largo < 8000 or float(numpy.sqrt((sono ** 2).mean())) < SUENA:
        return oyo
    oyo, sono = oyo[-largo:].astype(numpy.float32), sono[-largo:].astype(numpy.float32)
    tarda = _tarda(oyo, sono)
    hueco = numpy.zeros(abs(tarda), numpy.float32)
    llega, suena = _tonos(oyo), _tonos(numpy.concatenate([hueco, sono])[:largo] if tarda >= 0 else numpy.concatenate([sono[-tarda:], hueco]))
    cuantos = len(suena)
    relleno = numpy.concatenate([numpy.zeros((TOMAS, VENTANA // 2 + 1), numpy.complex64), suena, numpy.zeros((ANTES, VENTANA // 2 + 1), numpy.complex64)])
    tomas = numpy.stack([relleno[TOMAS - k:TOMAS - k + cuantos] for k in range(-ANTES, TOMAS - ANTES)], axis=2).transpose(1, 0, 2)      # tono, momento, toma
    llega = llega.T[:, :, None]
    al_reves, queda = tomas.conj().transpose(0, 2, 1), llega
    minimo = 1e-3 * (numpy.abs(llega) ** 2).mean(axis=1, keepdims=True) + 1e-9
    for vuelta in range(3):                                       # donde sobra mucho hablabas tú: en la siguiente vuelta cuenta menos
        pesa = al_reves / numpy.maximum(numpy.abs(queda) ** 2, minimo).transpose(0, 2, 1) if vuelta else al_reves
        igual = pesa @ tomas
        firme = 1e-3 * numpy.trace(igual, axis1=1, axis2=2).real / TOMAS + 1e-6
        queda = llega - tomas @ numpy.linalg.solve(igual + firme[:, None, None] * numpy.eye(TOMAS, dtype=numpy.float32), pesa @ llega)
    return _sonido(queda[:, :, 0].T, largo)
