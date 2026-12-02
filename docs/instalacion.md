# Instalar Brooh

Hay dos formas: **descargar la app lista** (la más fácil) o **correrla desde el código** (para programar).

---

## Opción 1: descargar la app lista

Cada versión trae dos archivos (en **Assets**) en la página de
**[Versiones (Releases)](https://github.com/AlanMartinezzzz/MyBrooh/releases)**:

| Sistema | Archivo |
|---|---|
| Windows 10 / 11 | `Brooh-Windows.zip` |
| Mac con chip de Apple (M1, M2, M3… o A18 Pro, como el MacBook Neo) | `Brooh-Mac.zip` |

### Windows
1. Descarga `Brooh-Windows.zip` y descomprímelo (clic derecho → **Extraer todo**).
2. Mueve la carpeta `Brooh` a donde quieras dejarla (por ejemplo, `Documentos`).
3. Abre `Brooh.exe`.
4. Si Windows muestra **«Windows protegió su PC»**, toca **Más información → Ejecutar de todas formas**.
   Sale porque Brooh todavía no tiene firma digital de pago, no porque tenga algo malo.
5. Para que se abra al encender la computadora: despierta a Brooh → ⚙ **Opciones** → **Iniciar con Windows**.

> Para convertir Word, Excel o PowerPoint a PDF necesitas Microsoft Office o
> [LibreOffice](https://www.libreoffice.org/) (gratis). Las imágenes no necesitan nada.

### Mac
1. Descarga `Brooh-Mac.zip`. Safari lo descomprime solo; si no, haz doble clic.
2. Arrastra **Brooh** a tu carpeta **Aplicaciones**.
3. La primera vez, **clic derecho sobre Brooh → Abrir → Abrir**. macOS lo pide porque Brooh todavía no está
   firmado por Apple. Si aun así no te deja, abre **Terminal** y escribe:
   ```
   xattr -dr com.apple.quarantine /Applications/Brooh.app
   ```
4. Acepta los permisos que pide macOS:
   - **Automatización** (Spotify, Música y tu navegador): para la isla de música y el escudo contra distracciones.
   - **Accesibilidad** (solo si usas Firefox): para cerrar pestañas de distracción.

   Si dijiste que no, los cambias en **Ajustes del Sistema → Privacidad y seguridad**.
5. Brooh vive arriba, debajo de la barra de menús, y no aparece en el Dock. Para salir: despiértalo → ⏻.
6. Para que se abra al entrar a tu Mac: ⚙ **Opciones** → **Iniciar con tu Mac**.

**En Mac todavía no están:** leer texto en Captura (OCR), la GPU en Rendimiento y el Modo juego.

---

## Opción 2: desde el código (para programar)

Necesitas [Python 3.12](https://www.python.org/downloads/) y [Git](https://git-scm.com/).

```
git clone https://github.com/AlanMartinezzzz/MyBrooh.git
```

| | Windows | Mac |
|---|---|---|
| Probar (modo depuración) | doble clic en `Brooh/probar.bat` | doble clic en `Brooh/probar.command` |
| Construir e instalar | `Brooh/actualizarBrooh.bat` | `Brooh/actualizarBrooh.command` |

En Mac, si un `.command` no abre, ejecuta una vez en Terminal: `chmod +x Brooh/*.command`.

---

## Desinstalar
- **Windows:** apaga «Iniciar con Windows» en Opciones, cierra Brooh y borra su carpeta.
- **Mac:** apaga «Iniciar con tu Mac» en Opciones, cierra Brooh y arrastra `Brooh.app` a la papelera.
- Tus datos (temas del modo enfoque, progreso, configuración) están en la carpeta `.brooh` de tu usuario;
  bórrala si quieres empezar de cero.
