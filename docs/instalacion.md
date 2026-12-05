# Instalar Brooh 1.0 Beta

Solo son tres pasos: **descargar, descomprimir y liberar a Brooh.** No hay que instalar nada más.

---

## 1. Descarga
Entra a **[Brooh 1.0 Beta 3](https://github.com/AlanMartinezzzz/MyBrooh/releases/tag/v1.0.0-beta.3)**, baja hasta
**Assets** y toca el archivo de tu computadora:

| Tu computadora | Descarga |
|---|---|
| 🪟 Windows 10 u 11 | **`Brooh-Windows.zip`** |
| 🍎 Mac con chip de Apple (M1, M2, M3, M4… o A18 Pro, como el MacBook Neo) | **`Brooh-Mac.zip`** |

---

## 2. Descomprime

**🪟 Windows:** en **Descargas**, haz clic derecho sobre `Brooh-Windows.zip` → **Extraer todo…** → **Extraer**.
Se abre la carpeta **Brooh**. Puedes moverla a donde quieras (por ejemplo, **Documentos**).

**🍎 Mac:** en **Descargas**, haz doble clic en `Brooh-Mac.zip` (Safari a veces lo descomprime solo).
Arrastra **Brooh** a la carpeta **Aplicaciones**.

---

## 3. Libera a Brooh

**🪟 Windows**
1. Dentro de la carpeta **Brooh**, abre **`Brooh.exe`** (el que tiene el ícono de Brooh).
2. Si aparece **«Windows protegió su PC»**, toca **Más información** → **Ejecutar de todas formas**.
   Solo pasa la primera vez.

**🍎 Mac**
1. En **Aplicaciones**, abre **Brooh** (el que tiene el ícono de Brooh) con doble clic. No entres a sus carpetas
   ni abras archivos de adentro.
2. Si macOS dice que **no puede comprobar que Brooh no tenga software malicioso**:
   - toca **Aceptar** (o **Listo**);
   - abre **Ajustes del Sistema → Privacidad y seguridad**, baja hasta el final y toca **Abrir igualmente**;
   - confirma con tu contraseña o Touch ID.

   Solo pasa la primera vez.
3. Cuando Brooh te pida permiso para controlar **Spotify**, **Música** o tu **navegador**, toca **Permitir**.
   Es para la isla de música y el escudo contra distracciones.

> **¿Por qué salen esos avisos?** Brooh es gratis y todavía no tiene la firma digital de pago de Microsoft
> y de Apple. El aviso no significa que tenga algo malo.

**¡Listo! 🎉** Verás una presentación corta y luego Brooh se acomoda arriba de tu pantalla.

---

## Primeros pasos con Brooh

| Quiero… | Hago… |
|---|---|
| Despertar a Brooh | Paso el mouse por encima de Brooh (arriba, al centro) |
| Ver mis islas (música, hora y clima, rendimiento) | Ya están junto a Brooh; toca una para ver más |
| Que una isla muestre más o menos | Paso el mouse por la isla y uso **−** / **+** debajo |
| Concentrarme | ⏱ **Modo enfoque**: escribo qué voy a hacer y toco **Empezar** |
| Convertir o unir PDF | 📄 **Herramientas PDF**: arrastro mis archivos encima de Brooh |
| Copiar el texto de una imagen o de la pantalla | ✂️ **Captura inteligente** → **Recortar pantalla** (solo Windows por ahora) |
| Preguntarle algo a la IA | 💬 **Brooh IA** o **Ctrl + Shift + Espacio** (es opcional: la primera vez te pregunta si la quieres y te guía en 3 pasos) |
| Que se abra al encender la compu | ⚙ **Opciones** → **Iniciar con Windows** / **Iniciar con tu Mac** |
| Cerrar Brooh | Lo despierto → ⏻ |

Guía completa: **[Cómo usar Brooh](guia-de-uso.md)**.

---

## Lo que trae esta beta
- ✅ **Windows:** todas las funciones.
- ✅ **Mac:** todas, menos leer texto en Captura (OCR), la GPU en Rendimiento y el Modo juego. Llegan pronto.
- 📄 **Convertir Word, PowerPoint o Excel a PDF:**
  - **Windows:** con Microsoft Office o [LibreOffice](https://www.libreoffice.org/download/) (gratis).
  - **Mac:** con **Pages**, **Keynote** o **Numbers** (gratis; casi todas las Mac ya las traen, y si no, están en
    el App Store) o con [LibreOffice](https://www.libreoffice.org/download/). La primera vez, toca **Permitir**
    cuando Brooh pida usar esa app.
  - Las imágenes y los PDF no necesitan nada.
- 🔒 **Tus datos se quedan en tu computadora:** temas, progreso y configuración se guardan en la carpeta
  `.brooh` de tu usuario y Brooh no los sube a ningún lado. Solo usa internet para el clima (la ciudad) y, si
  pones una clave en Brooh IA, para la nube. Con Ollama, la IA piensa en tu PC, sin internet.

## Si algo sale mal al instalar
- **«Safari no puede reanudar la descarga»** o **la descarga se cortó:** borra el archivo a medias
  (`Brooh-Mac.zip.download` en Mac, o el que termina en `.crdownload` en Chrome) y vuelve a tocar el `.zip` en la
  página de la versión. No uses «reanudar»: el enlace de GitHub caduca y hay que empezar de cero. Mientras
  descarga, no cierres la tapa ni el navegador.
- **«El archivo está dañado» (Mac):** abre **Terminal** y escribe `xattr -dr com.apple.quarantine /Applications/Brooh.app`,
  y luego ábrelo otra vez.
- **Windows no deja extraer el zip:** clic derecho en el zip → **Propiedades** → marca **Desbloquear** → **Aceptar**,
  y extrae otra vez.

## ¿Algo falló?
Es una beta, así que tu ayuda vale mucho. Abre un **[reporte (Issue)](https://github.com/AlanMartinezzzz/MyBrooh/issues/new)**
y cuenta qué pasó, en qué computadora, y si puedes agrega una captura.

## Quitar Brooh
1. En ⚙ **Opciones**, apaga **Iniciar con Windows** / **Iniciar con tu Mac**.
2. Cierra Brooh (⏻).
3. **Windows:** borra la carpeta **Brooh**. **Mac:** arrastra **Brooh** de Aplicaciones a la Papelera.
4. (Opcional) Para borrar también tus datos, elimina la carpeta `.brooh` de tu usuario.
