# Requisitos del sistema

Qué necesita tu computadora para usar Brooh. Tiene dos partes:

- **Brooh** (las islas, las herramientas de archivos y PDF, el modo enfoque, las capturas, el manual): casi no
  pide nada.
- **Brooh IA** (el chat con inteligencia artificial, **opcional**): es lo que más pide, y depende de dónde quieras
  que piense Brooh: en tu computadora o en la nube.

## Respuesta rápida

| Si tienes… | Puedes usar |
|---|---|
| Windows 10 (1809 o más nuevo) u 11, de 64 bits, o una Mac con chip de Apple y macOS 14 o más nuevo | **Brooh completo**, sin IA o con IA en la nube |
| Lo anterior + 8 GB de RAM y unos 6 GB libres | **IA en tu computadora** (cerebro Ligero, el recomendado) |
| Lo anterior + 32 GB de RAM y unos 16 GB libres | **El máximo**: el cerebro más potente + voz + oído |

## 1. Brooh (sin IA)

| | 🪟 Windows | 🍎 Mac |
|---|---|---|
| **Sistema mínimo** | Windows 10 versión 1809 o más nueva, o Windows 11 | macOS 14 (Sonoma) o más nuevo |
| **Procesador** | 64 bits (x64) | Chip de Apple: M1, M2, M3, M4… (los Mac con procesador Intel **no** son compatibles) |
| **Descarga** | `Brooh-Windows.zip` | `Brooh-Mac.zip` |
| **Instalar algo más** | No | No |
| **Internet** | Solo para el clima, la nube de la IA y las descargas opcionales | Igual |
| **Pantalla** | Cualquiera. Funciona con varios monitores | Igual |

**Qué trae y qué no necesita**
- Brooh trae su **propio convertidor** de Word, Excel y PowerPoint a PDF. Si tienes Microsoft Office o
  [LibreOffice](https://www.libreoffice.org/), los usa para formatos viejos como `.doc`.
- **Música:** funciona con el reproductor que ya uses (por ejemplo, Spotify), a través de Windows o macOS.
- **Modo juego (Windows):** la primera vez, Brooh ofrece descargar PresentMon (gratis, de Intel) y pide un permiso
  de Windows para mostrar los FPS.
- **Capturas con texto (OCR):** en Windows usa el reconocimiento de texto de Windows; en Mac, el de macOS.
- **Sin internet:** todo funciona, excepto el clima, la nube de la IA y las descargas.

## 2. Cómo saber qué tiene tu computadora

**🪟 Windows**
- *Versión:* presiona `Windows + R`, escribe `winver` y Enter. Debe decir Windows 10 (versión 1809 o más nueva)
  u 11.
- *Memoria (RAM):* `Ctrl + Shift + Esc` → pestaña **Rendimiento** → **Memoria**.
- *Tarjeta gráfica y su memoria:* en esa misma ventana, **GPU** → mira «Memoria de GPU dedicada».
- *Espacio libre:* **Este equipo** → mira tu disco `C:`.

**🍎 Mac**
- Menú  → **Acerca de este Mac**. Ahí ves el **chip** (debe decir Apple M…), la **memoria** y la versión de macOS.
- *Espacio libre:* Ajustes del Sistema → General → Almacenamiento.

> No tienes que hacer estas cuentas a mano: al activar Brooh IA, el asistente revisa tu memoria, tu espacio libre y
> tu tarjeta gráfica, y te recomienda el cerebro correcto.

## 3. Brooh IA: de lo mínimo a lo máximo

Brooh IA puede pensar **en tu computadora** (los datos no salen de ella) o **en la nube** (gasta internet, no
memoria). Si piensa en tu computadora, usa un «cerebro»: un archivo de inteligencia artificial que se descarga una
sola vez.

| Nivel | Cerebro | RAM mínima | RAM para ir fluido | Tarjeta gráfica (opcional) | Descarga | Espacio libre total* |
|---|---|---|---|---|---|---|
| **Básico** | Mini (`qwen2.5:1.5b`) | 4 GB | 6 GB | 2 GB | 1 GB | 3 GB |
| **Recomendado** | Ligero (`llama3.2:3b`) | 6 GB | 8 GB | 4 GB | 2 GB | 4 GB |
| **Alto** | Estándar (`qwen3.5:4b`) | 8 GB | 12 GB | 4 GB | 3.3 GB | 5.3 GB |
| **Máximo** | Pro (`qwen2.5:14b`) + voz + oído | 18 GB | 32 GB | 12 GB | 9 GB + 0.23 GB | ≈ 11.2 GB |

\* Descarga del cerebro **más 2 GB de margen** que Brooh pide libres. En **Windows**, Ollama también ocupa unos
**4 GB** al instalarse (una sola vez): suma eso al espacio libre. Mientras se instala, Brooh pide **6 GB** libres para él.

**Qué significa cada columna**
- **RAM mínima:** con menos, el cerebro no cabe y Brooh no te deja elegirlo.
- **RAM para ir fluido:** con esa memoria (o con la tarjeta gráfica de la columna siguiente) las respuestas salen
  rápido. Con menos, funciona pero más lento.
- **Tarjeta gráfica:** si tienes una con esa memoria, Brooh la aprovecha y responde mucho más rápido. No es
  obligatoria.
- **En Mac con chip de Apple** no hay gráfica aparte: usa la misma memoria del equipo, así que lo que cuenta es la
  columna de RAM. Y va muy bien.

**¿Qué nivel es para mí?**
- **Básico:** laptops de oficina o antiguas. Responde simple y corto, pero funciona.
- **Recomendado:** la mayoría de laptops actuales. El mejor equilibrio entre calidad y velocidad.
- **Alto:** equipos con 16 GB o con tarjeta gráfica dedicada. Respuestas más completas.
- **Máximo:** equipos potentes (32 GB o más, o Mac con mucha memoria). Es el cerebro más capaz.

### Lo que pide Ollama (el programa que corre el cerebro)

Brooh usa [Ollama](https://ollama.com/download) (gratis) para el cerebro en tu computadora. En Windows lo descarga (2 GB) y lo instala
solo cuando dices que sí; en Mac te guía para instalarlo.
- **Windows:** Windows 10 22H2 o más nuevo. Si tienes tarjeta **NVIDIA**, controladores 551.61 o más nuevos; si
  es **AMD**, un controlador Radeon reciente.
- **Mac:** macOS 14 (Sonoma) o más nuevo.
- Brooh descarga el cerebro la primera vez; luego funciona sin internet.
- Para liberar espacio, puedes borrar los cerebros que no uses desde Brooh IA.

### La nube (Gemini, opcional)
- Debes tener **18 años o más**: lo pide Google.
- En la Unión Europea, Islandia, Liechtenstein, Noruega, Suiza y el Reino Unido, Google pide una **clave de pago** para usar Gemini desde un programa como Brooh.
  Ahí la clave gratis no se debe usar. Brooh IA en tu PC funciona igual en todas partes.
- Necesitas internet y una **clave gratis** de [Google AI Studio](https://aistudio.google.com/apikey).
- **No gasta memoria** de tu computadora, así que sirve para equipos modestos.
- Lo que le preguntas lo recibe Google (en el plan gratis puede usarlo para mejorar sus productos). Brooh te
  **avisa antes** de mandar algo a la nube.
- El plan gratis tiene un límite de preguntas por día.

### Voz y oído (opcional)
| Función | Qué necesita | Descarga |
|---|---|---|
| **Que Brooh te hable** | La voz de tu sistema (sin descarga) o una voz natural con diez voces. La natural usa unos 280 MB de memoria mientras habla | ≈ 123 MB (solo la natural) |
| **Que Brooh te escuche** | Micrófono y el permiso de tu sistema. Funciona sin internet | ≈ 145 MB |

## 4. Preguntas frecuentes

**¿Funciona en Windows 7, 8 o 8.1?** No. Necesita Windows 10 (1809 o más nuevo) u 11.

**¿Y en un Mac con procesador Intel?** No. Solo Mac con chip de Apple (M1 en adelante).

**¿Y en Linux?** Todavía no. Está en los planes.

**¿Necesito tarjeta gráfica?** No. Para Brooh no. Para la IA en tu computadora ayuda mucho, pero sin ella también
funciona, más lento.

**Tengo solo 4 GB de RAM, ¿puedo usar la IA?** Sí, con el cerebro Mini, o usando la nube (que no gasta memoria).

**¿Brooh me va a trabar el equipo?** Brooh suelta el cerebro de la memoria 2 minutos después de la última
respuesta, y la IA es opcional: puedes desactivarla en Brooh IA → Privacidad y todo lo demás sigue igual.

**¿Mi computadora no alcanza para lo que quiero?** Brooh te lo avisa y sugiere un cerebro más pequeño o la nube.

Volver a: [Cómo instalar](instalacion.md) · [Guía de uso](guia-de-uso.md)

---
Fuentes de requisitos de terceros: [Qt — plataformas compatibles](https://doc.qt.io/qt-6.10/supported-platforms.html)
· [Ollama en Windows](https://docs.ollama.com/windows).
