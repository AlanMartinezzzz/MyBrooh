"""El micrófono sin los filtros de Windows (WASAPI «raw», solo Windows).

Windows y el fabricante limpian el sonido antes de dárselo a los programas: borran el ruido y suben la voz. Eso sirve para
saber cuándo hablas, pero deforma las palabras. Medido con una voz de verdad en una laptop: el mismo «Oye Brooh» se
entendió 2 de 10 veces limpio y 10 de 10 sin filtros. No guarda nada: cada pedacito espera en memoria a que el Oido lo pida.

Junto con el micrófono oye lo que sale por las bocinas (WASAPI «loopback»), para que sin_video.py se lo quite a tu voz.
"""
import ctypes
import logging
import threading
import time
from collections import deque
from ctypes import POINTER, c_int, c_ubyte, c_uint32, c_uint64, c_ulong

import comtypes
from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
from pycaw.api.audioclient import IAudioClient
from pycaw.api.audioclient.depend import WAVEFORMATEX
from pycaw.api.mmdeviceapi import IMMDeviceEnumerator
from pycaw.constants import CLSID_MMDeviceEnumerator

registro = logging.getLogger("brooh")


class IAudioCaptureClient(IUnknown):
    _iid_ = GUID("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
    _methods_ = (
        COMMETHOD([], HRESULT, "GetBuffer", (["out"], POINTER(POINTER(c_ubyte)), "datos"),
                  (["out"], POINTER(c_uint32), "cuadros"), (["out"], POINTER(c_ulong), "banderas"),
                  (["out"], POINTER(c_uint64), "posicion"), (["out"], POINTER(c_uint64), "reloj")),
        COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32, "cuadros")),
        COMMETHOD([], HRESULT, "GetNextPacketSize", (["out"], POINTER(c_uint32), "cuadros")),
    )


class Propiedades(ctypes.Structure):
    _fields_ = [("cbSize", c_uint32), ("bIsOffload", c_int), ("eCategory", c_int), ("Options", c_int)]


class IAudioClient2(IAudioClient):
    _iid_ = GUID("{726778CD-F60A-4EDA-82DE-E47610CD78AA}")
    _methods_ = (
        COMMETHOD([], HRESULT, "IsOffloadCapable", (["in"], c_int, "categoria"), (["out"], POINTER(c_int), "puede")),
        COMMETHOD([], HRESULT, "SetClientProperties", (["in"], POINTER(Propiedades), "propiedades")),
    )


class Bocinas:
    """Lo que suena en la computadora, acomodado por la hora en que sonó: así se puede comparar con el micrófono."""
    GUARDA = 16000 * 2                              # muestras: con 2 segundos alcanza, el Oido las pide cada 40 ms

    def __init__(self):
        self.sono, self.fin = bytearray(), 0        # fin: en qué muestra termina, contadas desde que prendió la PC
        self.candado = threading.Lock()             # un hilo anota y el del Oido lee

    def anotar(self, reloj, datos):
        """reloj: la hora de Windows en que empezó este pedazo, en unidades de 100 ns."""
        empieza = reloj * 16000 // 10_000_000
        with self.candado:
            hueco = empieza - self.fin
            if abs(hueco) > 320 or not self.sono:   # hasta 20 ms es el reloj que brinca; más, es que no sonaba nada
                self.sono = self.sono + bytes(hueco * 2) if self.sono and 0 < hueco < self.GUARDA else bytearray()
                self.fin = empieza
            self.sono += datos
            self.fin += len(datos) // 2
            del self.sono[:-self.GUARDA * 2]

    def entre(self, empieza, cuantas):
        """Lo que sonó en esas muestras. Donde no sonó nada, silencio."""
        with self.candado:
            primera = self.fin - len(self.sono) // 2
            desde, hasta = max(empieza, primera), min(empieza + cuantas, self.fin)
            if desde >= hasta:
                return bytes(cuantas * 2)
            return bytes((desde - empieza) * 2) + bytes(self.sono[(desde - primera) * 2:(hasta - primera) * 2]) + bytes((empieza + cuantas - hasta) * 2)


class MicrofonoOriginal(threading.Thread):
    ESPERA = 0.06                                   # segundos: lo que suena puede llegar un poco después que el micrófono
    OPCIONES = 1                                    # AUDCLNT_STREAMOPTIONS_RAW: sin filtros
    BANDERAS = 0x80000000 | 0x08000000              # que Windows lo convierta a 16 kHz y un canal, con buena calidad

    def __init__(self, aparato):
        super().__init__(daemon=True)
        self.aparato, self.trozos, self.listo = aparato, deque(), threading.Event()
        self.seguir, self.funciona, self.suena = True, False, False
        self.bocinas, self.sigue = Bocinas(), 0
        self.desde = time.monotonic()

    def run(self):
        comtypes.CoInitialize()
        try:
            self._oir()
        except Exception as error:                  # no lo acepta (casi todos los Bluetooth) o se desconectó
            registro.debug("Voz: este micrófono no se puede oír sin filtros: %s", str(error))
        finally:
            self.funciona = False
            self.listo.set()
            comtypes.CoUninitialize()

    def _oir(self):
        enumerador = comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)
        cliente = enumerador.GetDevice(self.aparato).Activate(IAudioClient2._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioClient2)
        cliente.SetClientProperties(Propiedades(ctypes.sizeof(Propiedades), 0, 0, self.OPCIONES))
        captura = self._abrir(cliente, self.BANDERAS)
        self.funciona = True
        self.listo.set()                            # las bocinas se abren después: que no retrasen a tu voz
        bocinas, salida = self._abrir_bocinas(enumerador)
        while self.seguir:
            time.sleep(0.02)
            for reloj, datos in self._llego(captura):
                self.trozos.append((reloj, datos, time.monotonic()))
            if bocinas is not None:
                try:
                    for reloj, datos in self._llego(bocinas):
                        self.bocinas.anotar(reloj, datos)
                except Exception:                   # cambiaste de bocinas a audífonos: la próxima vez que abra el micrófono, abre las nuevas
                    bocinas = None
        cliente.Stop()
        if salida is not None:
            salida.Stop()

    @staticmethod
    def _abrir(cliente, banderas):
        formato = WAVEFORMATEX(1, 1, 16000, 32000, 2, 16, 0)
        cliente.Initialize(0, banderas, 10_000_000, 0, ctypes.pointer(formato), None)      # guarda 1 s, por si la PC se traba
        captura = cliente.GetService(IAudioCaptureClient._iid_).QueryInterface(IAudioCaptureClient)
        cliente.Start()
        return captura

    def _abrir_bocinas(self, enumerador):
        """Lo que sale por las bocinas. Sin esto el micrófono sirve igual, solo que no se le puede quitar el video."""
        try:
            salida = enumerador.GetDefaultAudioEndpoint(0, 1).Activate(IAudioClient._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioClient)
            return self._abrir(salida, self.BANDERAS | 0x00020000), salida                  # 0x00020000: LOOPBACK
        except Exception as error:
            registro.info("Voz: no puedo saber qué suena en las bocinas: %s", type(error).__name__)
            return None, None

    @staticmethod
    def _llego(captura):
        while captura.GetNextPacketSize():
            datos, cuadros, banderas, _, reloj = captura.GetBuffer()
            trozo = bytes(cuadros * 2) if banderas & 0x2 else ctypes.string_at(datos, cuadros * 2)      # 0x2: silencio
            captura.ReleaseBuffer(cuadros)
            yield reloj, trozo

    def lee(self):
        """(lo que oyó desde la última vez, lo que sonaba en las bocinas en ese mismo rato), o None si dejó de funcionar."""
        if not self.funciona:
            return None if self.listo.is_set() else (b"", b"")      # todavía se está abriendo
        oyo, sono, ahora = b"", b"", time.monotonic()
        while self.trozos and ahora - self.trozos[0][2] > self.ESPERA:
            reloj, datos, _ = self.trozos.popleft()
            oyo += datos
            sono += self.bocinas.entre(self._muestra(reloj, len(datos) // 2), len(datos) // 2)
        self.suena = self.suena or any(oyo)
        return oyo, sono

    def no_entrega(self):
        """Lleva abierto un buen rato y no ha dado ni un sonido. Con la PC ocupada puede tardar en empezar: eso no cuenta."""
        return not self.suena and time.monotonic() - self.desde > 2

    def _muestra(self, reloj, cuantas):
        """En qué muestra empieza este pedazo. Van uno tras otro: el reloj solo cuenta si de verdad faltó algo."""
        empieza = reloj * 16000 // 10_000_000
        if abs(empieza - self.sigue) <= 320:
            empieza = self.sigue
        self.sigue = empieza + cuantas
        return empieza

    def cerrar(self):
        self.seguir = False
