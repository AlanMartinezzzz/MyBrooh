"""Los bajos de lo que suena: Brooh escucha la salida de tus bocinas (WASAPI «loopback», solo Windows) y mide la
energía de 40 a 150 Hz, donde viven el bombo y el bajo. No graba nada: cada pedacito se analiza y se tira.

    Oido        el análisis (sin Windows): muestras → bajo (0 a 1) y cada bombo
    LectorBajos el hilo que escucha las bocinas y le pasa las muestras al Oido
"""
import ctypes
import time
from collections import deque

import numpy as np
from PySide6.QtCore import QThread

import logging

registro = logging.getLogger("brooh")

GRAVES = (40, 150)          # Hz: el bombo y el bajo
VENTANA = 2048              # muestras por análisis (~43 ms a 48 kHz): ve hasta 23 Hz de detalle


class Oido:
    """Recibe muestras (mono, float) y dice qué tan fuerte van los bajos y cuándo pegó un bombo."""

    def __init__(self, frecuencia=48000):
        self.frecuencia = frecuencia
        self.muestras = np.zeros(VENTANA, dtype=np.float32)
        hz = np.fft.rfftfreq(VENTANA, 1 / frecuencia)
        self.graves = (hz >= GRAVES[0]) & (hz <= GRAVES[1])
        self.medios = (hz > 300) & (hz <= 4000)          # para comparar: ¿los graves mandan?
        self.ventana = np.hanning(VENTANA).astype(np.float32)
        self.historia = deque(maxlen=43)           # ~1 s de energías: lo «normal» de esta canción
        self.techo = 1e-6                           # la energía más fuerte reciente, para que bajo vaya de 0 a 1
        self.bajo = 0.0
        self.bombos = 0                             # cuántos bombos van: quien lo lea ve si hubo uno nuevo
        self.ultimo_bombo = -1.0
        self.golpes = deque(maxlen=16)             # cuándo pegó cada bombo: de ahí salen el tempo y el estilo

    def escuchar(self, nuevas, ahora=None):
        """Agrega muestras nuevas y analiza la última ventana. ahora: para las pruebas."""
        ahora = time.monotonic() if ahora is None else ahora
        nuevas = np.asarray(nuevas, dtype=np.float32)[-VENTANA:]
        self.muestras = np.roll(self.muestras, -len(nuevas))
        self.muestras[-len(nuevas):] = nuevas
        espectro = np.abs(np.fft.rfft(self.muestras * self.ventana))
        energia = float(espectro[self.graves].sum())
        # cuánto más fuertes son los graves que los medios, por cada Hz: un bombo da 10 o más; un platillo o una voz, ~1
        manda = float(espectro[self.graves].mean() / (espectro[self.medios].mean() + 1e-9))
        self.techo = max(energia, self.techo * 0.995)                   # baja despacio: se adapta al volumen
        normal = sum(self.historia) / len(self.historia) if self.historia else energia
        self.historia.append(energia)
        self.bajo = min(1.0, energia / self.techo) * min(1.0, max(0.0, (manda - 1.5) / 4)) if self.techo > 1e-3 else 0.0
        # bombo: los graves saltan muy por encima de lo normal, y no justo después de otro (un bombo dura ~120 ms)
        if energia > normal * 1.4 and energia > self.techo * 0.35 and manda > 4 and ahora - self.ultimo_bombo > 0.12:
            self.bombos += 1
            self.ultimo_bombo = ahora
            self.golpes.append(ahora)


    def baile(self, ahora=None):
        """Qué baile pide la canción, por su tempo y por qué tan parejo cae el bombo:
        tranquila (sin bombo o lenta), urbana (reggaetón, hip hop: 75 a 105 golpes por minuto),
        electronica (rápida y con el bombo en cada tiempo, como reloj) o pop (lo demás con ritmo).
        Devuelve (estilo, golpes por minuto)."""
        ahora = time.monotonic() if ahora is None else ahora
        recientes = [g for g in self.golpes if ahora - g < 6]
        if len(recientes) < 4 or ahora - recientes[-1] > 2.0:
            return "tranquila", 0
        pasos = sorted(b - a for a, b in zip(recientes, recientes[1:]))
        centro = pasos[len(pasos) // 4: len(pasos) - len(pasos) // 4]
        paso = sum(centro) / len(centro)                                # la mitad de en medio: un golpe perdido no la mueve
        bpm = 60 / paso
        while bpm > 165:                                                # contó medios tiempos
            bpm /= 2
        while bpm < 50:                                                 # contó cada dos tiempos
            bpm *= 2
        parejo = sum(abs(x - paso) for x in pasos) / len(pasos) / paso < 0.12
        if bpm < 75:
            return "tranquila", round(bpm)
        if bpm <= 105:
            return "urbana", round(bpm)
        if bpm >= 118 and parejo:
            return "electronica", round(bpm)
        return "pop", round(bpm)

class LectorBajos(QThread):
    """Escucha las bocinas con WASAPI loopback y alimenta un Oido. Si algo falla (Mac, sin bocinas), se apaga solo y
    Brooh sigue con el medidor de volumen de siempre."""

    def __init__(self):
        super().__init__()
        self.oido, self.seguir, self.funciona = None, True, False

    def run(self):
        try:
            import comtypes
            from comtypes import GUID, COMMETHOD, HRESULT, IUnknown
            from ctypes import POINTER, c_ubyte, c_uint32, c_uint64, c_ulong
            from pycaw.api.audioclient import IAudioClient
            from pycaw.api.mmdeviceapi import IMMDeviceEnumerator
            from pycaw.constants import CLSID_MMDeviceEnumerator

            class IAudioCaptureClient(IUnknown):
                _iid_ = GUID("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
                _methods_ = (
                    COMMETHOD([], HRESULT, "GetBuffer", (["out"], POINTER(POINTER(c_ubyte)), "datos"),
                              (["out"], POINTER(c_uint32), "cuadros"), (["out"], POINTER(c_ulong), "banderas"),
                              (["out"], POINTER(c_uint64), "posicion"), (["out"], POINTER(c_uint64), "reloj")),
                    COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32, "cuadros")),
                    COMMETHOD([], HRESULT, "GetNextPacketSize", (["out"], POINTER(c_uint32), "cuadros")),
                )

            comtypes.CoInitialize()
            oyo = False
            while self.seguir:                # si cambias de bocinas a audífonos, Windows lo corta: vuelve a escuchar
                try:
                    enumerador = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)
                    bocinas = enumerador.GetDefaultAudioEndpoint(0, 1)          # eRender, eMultimedia
                    cliente = bocinas.Activate(IAudioClient._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioClient)
                    formato = cliente.GetMixFormat()
                    f = formato.contents
                    canales, bits, por_cuadro = f.nChannels, f.wBitsPerSample, f.nBlockAlign
                    cliente.Initialize(0, 0x00020000, 1_000_000, 0, formato, None)   # compartido, LOOPBACK, búfer de 100 ms
                    captura = cliente.GetService(IAudioCaptureClient._iid_).QueryInterface(IAudioCaptureClient)
                    self.oido = Oido(f.nSamplesPerSec)
                    cliente.Start()
                    self.funciona = True
                    registro.info("Bajos: escuchando las bocinas (%s Hz, %s canales, %s bits)", f.nSamplesPerSec, canales, bits)
                    while self.seguir:
                        time.sleep(0.012)
                        trozos = []
                        while self.seguir and captura.GetNextPacketSize():
                            datos, cuadros, banderas, _, _ = captura.GetBuffer()
                            if cuadros and not banderas & 0x2:                   # 0x2: silencio
                                crudo = ctypes.string_at(datos, cuadros * por_cuadro)
                                tipo = np.float32 if bits == 32 else np.int16
                                trozo = np.frombuffer(crudo, dtype=tipo).reshape(-1, canales).mean(axis=1)
                                trozos.append(trozo if bits == 32 else trozo / 32768)
                            captura.ReleaseBuffer(cuadros)
                        if trozos:
                            self.oido.escuchar(np.concatenate(trozos))
                        elif self.oido.bajo:                                      # nada sonando: se apaga solito
                            self.oido.bajo *= 0.85
                    cliente.Stop()
                    oyo = True
                except Exception as error:
                    if not oyo and not self.funciona:          # nunca funcionó: sin bajos
                        raise
                    if self.funciona:                          # se avisa una vez, no cada segundo
                        registro.info("Bajos: cambió la salida de sonido, vuelvo a escuchar (%s)", error)
                    self.funciona, oyo = False, True
                    time.sleep(1.0)
        except Exception as error:                                        # Mac, sin bocinas, Windows raro: sin bajos
            registro.info("Bajos no disponibles: %s", error)
        finally:
            self.funciona = False
