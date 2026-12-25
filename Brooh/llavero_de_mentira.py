"""En una Mac, las pruebas no tocan tu Llavero: las claves se quedan en memoria y se olvidan al terminar.
(Las pruebas usan una carpeta de usuario de mentira, y ahí macOS no encuentra ningún Llavero.)"""
import sys


def poner(modulo):
    if sys.platform != "darwin":
        return
    claves = {}

    def guardar(clave, servicio="Brooh IA"):
        if not clave:
            claves.pop(servicio, None)
            return ""
        claves[servicio] = clave
        return "llavero"

    modulo.guardar_clave_segura = guardar
    modulo.leer_clave_segura = lambda guardada, servicio="Brooh IA": claves.get(servicio, "") if guardada == "llavero" else ""
    modulo.borrar_clave_segura = lambda servicio="Brooh IA": claves.pop(servicio, None)
