# Instalar Brooh

Son tres pasos: **descargar, descomprimir y abrir.** No hay que instalar nada más.
Antes de empezar, revisa que tu computadora sea compatible: **[Requisitos del sistema](requisitos.md)**.

Salta a tu sistema: **[🪟 Windows](#-windows)** · **[🍎 Mac](#-mac)**

---

## 🪟 Windows

**Necesitas:** Windows 10 (versión 1809 o más nueva) u 11, de 64 bits.

### 1. Descarga
1. Entra a **[la última versión de Brooh](https://github.com/AlanMartinezzzz/MyBrooh/releases/latest)**.
   Si no aparece, usa **[Brooh 1.0 Beta 4](https://github.com/AlanMartinezzzz/MyBrooh/releases)**.
2. Baja hasta **Assets** y toca **`Brooh-Windows.zip`**. Se guarda en tu carpeta **Descargas**.

### 2. Descomprime
1. Abre **Descargas** (`Windows + E` → **Descargas**).
2. Clic derecho sobre **`Brooh-Windows.zip`** → **Extraer todo…** → **Extraer**.
3. Se abre una carpeta llamada **Brooh**. Puedes moverla a donde quieras (por ejemplo, a **Documentos**).
   **No** abras Brooh desde dentro del `.zip` sin extraerlo: no funciona.

### Comprueba tu descarga (opcional)
Mira [cómo verificar el archivo](seguridad.md#comprueba-que-tu-descarga-no-fue-alterada-opcional-30-segundos).

### 3. Abre Brooh
1. Dentro de la carpeta **Brooh**, haz doble clic en **`Brooh.exe`** (el que tiene el ícono de Brooh).
2. Si aparece **«Windows protegió su PC»**: toca **Más información** → **Ejecutar de todas formas**.
   Solo pasa la primera vez.
3. Brooh te saluda y luego se acomoda arriba, al centro de tu pantalla.

**Para tenerlo siempre a mano:** en Brooh, **⚙ Ajustes → General → Iniciar con Windows**.

### Si algo sale mal (Windows)
| Problema | Solución |
|---|---|
| No me deja extraer el `.zip` | Clic derecho en el `.zip` → **Propiedades** → marca **Desbloquear** → **Aceptar**, y vuelve a extraer. |
| «Control inteligente de aplicaciones bloqueó Brooh» | Brooh todavía no tiene la firma de pago de Microsoft. Abre **Seguridad de Windows → Control de aplicaciones y navegador** y revisa la opción. Si no quieres cambiarla, espera a una versión firmada. |
| No veo a Brooh | Busca su ícono junto al reloj, abajo a la derecha (si no lo ves, toca la flechita **^**). Clic en el ícono para mostrarlo. |
| Brooh IA no me escucha | **Configuración → Privacidad y seguridad → Micrófono**: activa **Acceso al micrófono** y **Permitir que las aplicaciones de escritorio accedan al micrófono**. |
| La descarga se cortó | Borra el archivo a medias (termina en `.crdownload`) y vuelve a tocar el `.zip` en la página. |

### Actualizar Brooh (Windows)
**Con un clic:** cuando Brooh te avise, abre **⚙ Ajustes → Acerca de Brooh** y toca **Actualizar**. Brooh se
descarga, se cierra un momento y vuelve ya actualizado.

**A mano** (si tienes la Beta 3 o anterior, o si el botón dice **Descargar**):
1. Cierra Brooh: despiértalo → **⏻**.
2. Descarga el `Brooh-Windows.zip` nuevo y extráelo.
3. Borra la carpeta **Brooh** vieja y pon la nueva en el mismo lugar.
Tus ajustes, tu memoria y tus conversaciones **no se pierden**: viven en otra carpeta (`.brooh`, en tu usuario).

### Quitar Brooh (Windows)
1. **⚙ Ajustes → General** → apaga **Iniciar con Windows**.
2. Cierra Brooh (**⏻**) y borra la carpeta **Brooh**.
3. (Opcional) Para borrar también tus datos: `Windows + R` → escribe `%USERPROFILE%\.brooh` → Enter → borra esa
   carpeta.

---

## 🍎 Mac

**Necesitas:** una Mac con **chip de Apple** (M1, M2, M3, M4…) y **macOS 14 (Sonoma)** o más nuevo.
Las Mac con procesador Intel no son compatibles. ¿No sabes cuál tienes? Menú  → **Acerca de este Mac**:
debe decir **Chip Apple M…**.

### 1. Descarga
1. Entra a **[la última versión de Brooh](https://github.com/AlanMartinezzzz/MyBrooh/releases/latest)**.
   Si no aparece, usa **[Brooh 1.0 Beta 4](https://github.com/AlanMartinezzzz/MyBrooh/releases)**.
2. Baja hasta **Assets** y toca **`Brooh-Mac.zip`**. Se guarda en tu carpeta **Descargas**.

### 2. Descomprime y mueve a Aplicaciones
1. Abre **Finder → Descargas**.
2. Si ves **`Brooh-Mac.zip`**, haz doble clic para descomprimirlo. (Safari a veces lo descomprime solo: entonces ya
   verás **Brooh** directamente.)
3. Arrastra **Brooh** a **Aplicaciones** (en la barra lateral de Finder).

### 3. Abre Brooh
1. En **Finder → Aplicaciones**, haz doble clic en **Brooh**. No entres a sus carpetas ni abras archivos de adentro.
2. Si macOS dice que **no puede comprobar que Brooh no tenga software malicioso**:
   1. Toca **Listo** (o **Aceptar**).
   2. Abre **Ajustes del Sistema → Privacidad y seguridad** y baja hasta el final.
   3. Junto a «Se bloqueó Brooh…», toca **Abrir igualmente** y confirma con tu contraseña o Touch ID.
   Solo pasa la primera vez.
3. Brooh te saluda y luego se acomoda arriba, al centro de tu pantalla. En Mac, Brooh **no
   aparece en el Dock**: su ícono está en la **barra de menús**, arriba a la derecha.

**Para tenerlo siempre a mano:** en Brooh, **⚙ Ajustes → General → Iniciar con tu Mac**.

### Permisos en Mac
macOS te pide permiso la primera vez que Brooh necesita algo. Toca **Permitir** (o **OK**):

| Permiso | Cuándo lo pide | Para qué |
|---|---|---|
| **Automatización** (Spotify, Música, tu navegador) | Al poner música o usar el modo enfoque | Ver la canción y cerrar la pestaña que te distrae |
| **Grabación de pantalla** | La primera vez que usas **Captura → Recortar** | Tomar la foto de la pantalla. **Después de darlo, cierra Brooh y ábrelo otra vez.** |
| **Micrófono** | La primera vez que le hablas a Brooh IA | Escuchar tu voz. El audio solo sale de tu Mac si tú activas la plática en vivo |
| **Documentos** | Al abrir la **Libreta** o **Del celular** | Guardar ahí tus hojas y lo que mandas del celular |
| **Escritorio** | La primera vez que usas Brooh IA | Reconocer tus carpetas cuando le pides abrirlas |

Si dijiste que no por error: **Ajustes del Sistema → Privacidad y seguridad →** el permiso (**Micrófono**,
**Grabación de pantalla**, **Automatización** o **Archivos y carpetas**) → activa **Brooh**, ciérralo y ábrelo otra vez.

### Si algo sale mal (Mac)
| Problema | Solución |
|---|---|
| «Brooh está dañado y no puede abrirse» | Abre **Terminal** (Finder → Aplicaciones → Utilidades → Terminal), pega `xattr -dr com.apple.quarantine /Applications/Brooh.app`, presiona Enter y abre Brooh otra vez. |
| **Brooh no aparece en la lista de Micrófono** | Tu copia es de antes de la Beta 3 corregida. Descarga la versión más nueva (ver «Actualizar»). Si aun así no aparece, en Terminal pega `tccutil reset Microphone com.brooh.app`, abre Brooh y toca el micrófono: macOS preguntará. |
| **La Libreta o Del celular dicen que no pueden ver tus Documentos** | Activa **Brooh** en **Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas**. Luego cierra Brooh y ábrelo otra vez. |
| **Ya activé Grabación de pantalla (o Micrófono) y Brooh sigue pidiéndolo** | Pasa después de actualizar Brooh: macOS recuerda la copia vieja. Desde la Beta 4 corregida, Brooh borra solo su permiso viejo de pantalla y macOS te pregunta otra vez: acepta, cierra Brooh y ábrelo. Si sigue igual: en **Ajustes del Sistema → Privacidad y seguridad →** el permiso, selecciona **Brooh** y toca **−** para quitarlo. Cierra Brooh, ábrelo, toca **Captura → Recortar** (o el micrófono), acepta y vuelve a cerrar y abrir Brooh. Por Terminal es igual: `tccutil reset ScreenCapture com.brooh.app` (o `Microphone`). |
| Brooh no aparece en **Grabación de pantalla** | Toca **Captura → Recortar** una vez (así macOS lo agrega a la lista), actívalo y luego cierra y abre Brooh. |
| No veo a Brooh | Toca su ícono en la barra de menús, arriba a la derecha, y elige **Mostrar / ocultar Brooh**. |
| «Safari no puede reanudar la descarga» | Borra `Brooh-Mac.zip.download` de Descargas y vuelve a tocar el `.zip` en la página. No uses «reanudar». |

### Actualizar Brooh (Mac)
**Con un clic:** **Ajustes → Acerca de Brooh → Actualizar**, igual que en Windows.

**A mano** (Beta 3 o anterior, o si el botón dice **Descargar**):
1. Cierra Brooh: despiértalo → **⏻**.
2. Descarga y descomprime el `Brooh-Mac.zip` nuevo.
3. Arrastra el **Brooh** nuevo a **Aplicaciones** y toca **Reemplazar**.
4. La primera vez puede volver a salir el aviso de seguridad: repite el paso «Abrir igualmente».
Tus ajustes, tu memoria y tus conversaciones **no se pierden** (viven en la carpeta `.brooh` de tu usuario).

### Quitar Brooh (Mac)
1. **⚙ Ajustes → General** → apaga **Iniciar con tu Mac**.
2. Cierra Brooh (**⏻**) y arrastra **Brooh** de Aplicaciones a la **Papelera**.
3. (Opcional) Para borrar también tus datos: en Finder, `Cmd + Shift + G` → escribe `~/.brooh` → Enter → borra
   esa carpeta.

---

## Primeros pasos con Brooh

| Quiero… | 🪟 Windows | 🍎 Mac |
|---|---|---|
| Despertar a Brooh | Paso el mouse por encima de Brooh (arriba, al centro) | Igual |
| Ver más o menos de una isla | Paso el mouse por la isla y elijo **▪ ▪▪ ▪▪▪** debajo | Igual |
| Concentrarme | ⏱ **Modo enfoque**: elijo el tiempo y toco **Empezar** | Igual |
| Convertir o unir PDF | 📄 Arrastro mis archivos encima de Brooh | Igual |
| Copiar el texto de la pantalla | ✂️ **Captura → Recortar pantalla** | Igual (pide Grabación de pantalla) |
| Abrir los comandos rápidos | **Ctrl + Shift + Espacio** | **Control + Shift + Espacio** |
| Abrir Brooh IA | 💬, o escribo mi pregunta en los comandos | Igual |
| Hablarle a Brooh IA | **Ctrl + Alt + Espacio** | **Option + Shift + Espacio** |
| Pegar lo que copió Brooh | **Ctrl + V** | **⌘ + V** |
| Ver los FPS al jugar | ⚙ Ajustes → Islas → **Modo juego** | No disponible en Mac |
| Leer el manual | ⚙ Ajustes → General → **Manual de Brooh** | Igual |
| Cerrar Brooh | Lo despierto → **⏻** | Igual |

Al terminar la bienvenida se abre **Primeros pasos**, una lista que te lleva a cada herramienta. Brooh IA es opcional: la primera
vez te pregunta si la quieres y te guía en 4 pasos.
Guía completa: **[Cómo usar Brooh](guia-de-uso.md)**.

## Tus datos
Ajustes, progreso, memoria y conversaciones se guardan en la carpeta `.brooh` de tu usuario y Brooh no los sube a
ningún lado. Solo usa internet para el clima (el nombre de tu ciudad) si conectas tu Gmail, para
leer quién te escribe y, si pones una clave en Brooh IA, para la nube (siempre te avisa antes). Más detalle: [Políticas](politicas.md).

## ¿Algo falló?
Es una beta, así que tu ayuda vale mucho. Abre un **[reporte (Issue)](https://github.com/AlanMartinezzzz/MyBrooh/issues/new)**
y cuenta qué pasó, en qué computadora (Windows o Mac y su versión) y, si puedes, agrega una captura.
