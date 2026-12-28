# Políticas de Brooh

Versión de las políticas: **2026-12-24** · Aplica a Brooh 1.0 Beta 4 y posteriores.

Brooh es un asistente de escritorio gratuito y de código abierto, pensado para estudiantes universitarios. Este documento explica, en lenguaje claro,
qué hace Brooh con tu información y en qué condiciones lo puedes usar. La primera vez que abres Brooh te pide
aceptarlas; se piden de nuevo solo si cambian.

## 1. Tus datos se quedan en tu computadora
- Tus ajustes, temas de estudio, progreso, tareas y metas se guardan en la carpeta `.brooh` de tu usuario
  (`C:\Users\<tú>\.brooh` en Windows, `~/.brooh` en Mac).
- Brooh **no** tiene cuentas, servidores propios ni estadísticas de uso. No envía tus archivos, capturas ni
  textos a ningún lado.
- El historial del portapapeles vive solo en memoria y se borra al cerrar Brooh.
- Tu Libreta se guarda en `Documentos/Brooh/Libreta`, para que abras tus tareas sin Brooh.
- Puedes borrar todo en cualquier momento eliminando esas carpetas.

## 2. Cuándo usa internet
| Para qué | A dónde | Qué se envía |
|---|---|---|
| Clima de la isla Hoy | Open-Meteo (open-meteo.com) | El nombre de tu ciudad o sus coordenadas |
| Brooh IA con la nube (solo si pones tu clave y lo permites) | Google (Gemini API) | Tu pregunta, la conversación reciente, tu perfil, tus recuerdos y los documentos adjuntos de esa conversación, con correos, teléfonos, tarjetas y contraseñas tapados |
| Brooh IA: buscar lo que no sabe (se puede apagar; nunca con «Solo mi PC») | Google Noticias, Wikipedia y ExchangeRate-API | Tu pregunta, sin tu nombre ni la conversación. Nunca lo que parece privado ni tus documentos |
| Correo (solo si conectas tu Gmail) | Google (imap.gmail.com) | Tu correo y la contraseña de aplicación, para entrar. Brooh recibe quién escribe, el asunto y la hora |
| Agenda (solo si conectas un calendario) | El sitio de tu calendario (Google, Microsoft o tu universidad) | El enlace que pegaste, para leerlo. Brooh recibe los títulos y las fechas |
| Avisos de versión nueva (se puede apagar en Ajustes) | GitHub (api.github.com) | Nada personal: solo pregunta cuál es la última versión |
| Brooh IA: descargar e instalar Ollama en Windows (una vez, si dices que sí) | Ollama (ollama.com, que lo sirve desde GitHub) | Nada personal: solo la descarga |
| Brooh IA: descargar su cerebro (una vez) | Ollama (ollama.com) | Nada personal: solo la descarga del modelo |
| Brooh IA: descargar la voz natural (opcional, una vez) | GitHub (sherpa-onnx, modelo Supertonic 3) | Nada personal: solo la descarga |
| Brooh IA: descargar el oído (opcional, una vez) | Hugging Face (Whisper) | Nada personal: solo la descarga |
| Brooh IA: descargar el oído preciso (opcional, una vez) | GitHub (sherpa-onnx, modelo Parakeet) | Nada personal: solo la descarga |
| Brooh IA: descargar «Reconocer tu voz» (opcional, una vez) | GitHub (sherpa-onnx, modelo WeSpeaker) | Nada personal: solo la descarga |
| Modo juego (Windows) | GitHub (PresentMon de Intel) | Nada personal: solo la descarga del programa |

## 3. Brooh IA (opcional)
- Está **apagada** hasta que dices que sí. Si eliges «No, gracias», Brooh no descarga nada ni registra el atajo.
- Con **Sí, descargar todo**, Brooh baja lo que la pantalla enseña con su tamaño: Ollama, un cerebro, su oído, su voz y Reconocer tu voz. En Windows también **instala Ollama por ti**, un
  programa gratis de otra empresa con [sus propios términos](https://ollama.com/terms), después de comprobar su firma. Lo quitas cuando quieras en la configuración de Windows.
- Por defecto todo se procesa **en tu computadora** con Ollama. Tus conversaciones, tu perfil, tus recuerdos y el
  texto de tus documentos se guardan solo en `.brooh/ia`.
- La **nube** (Gemini de Google) solo se usa si pones tu propia clave y confirmas que tienes **18 años o más**: es la
  edad que pide Google. Sin confirmarlo, Brooh no le envía nada. En la Unión Europea, Islandia, Liechtenstein,
  Noruega, Suiza y el Reino Unido, Google pide además que la clave sea de pago. Todo lo demás funciona sin la nube. Antes de enviar algo, Brooh te avisa qué
  recibirá Google y te pide confirmar (puedes elegir «No volver a preguntar» o cambiarlo en Ajustes → Privacidad).
  Si un documento adjunto parece tener datos privados, te pregunta siempre antes de mandarlo.
  Antes de enviar, Brooh tapa correos, teléfonos, tarjetas y contraseñas; los reconoce por su forma, así que un
  nombre no se tapa. Lo que envías queda sujeto a los términos de Google: en el plan gratis, Google puede usarlo para
  mejorar sus productos y personas pueden revisarlo; con facturación no lo usa para entrenar, pero lo guarda hasta
  55 días para detectar abusos. Brooh no puede prometer que nadie lo verá. Cada respuesta indica si vino de tu PC (LOCAL) o de la nube (NUBE).
- Lo que parece privado (contraseñas, números de tarjeta, correos) lo responde tu PC cuando tiene cerebro.
- Tu clave se guarda **cifrada**: con DPAPI de Windows (solo tu usuario puede leerla) o en el Llavero de macOS.
  Nunca en texto plano.
- **Lo que aprende de ti:** si cuentas tu nombre, tu carrera, tus gustos o la fecha de un examen, Brooh IA lo anota **en tu computadora** para recordarlo. No anota salud, dinero ni
  contraseñas si no se lo pides. Nada de esto va a la nube, ni las respuestas donde lo usó. Se apaga en «Lo que sé de ti» → Recuerdos.
- **Tus avisos y tareas:** quedan en tu disco. Lo que Brooh IA te contesta sobre ellos tampoco va a la nube.
- En «Lo que sé de ti» puedes ver, editar, exportar y borrar todo lo que Brooh IA guarda.
- **Tu voz:** si le hablas, Brooh graba solo mientras escucha (lo indica en pantalla) y la convierte en texto
  **en tu computadora** con Whisper o Parakeet. El audio no se guarda ni se envía, salvo en la plática en vivo. Lo que Brooh dice en voz alta se genera
  también en tu computadora.
- **Plática en vivo con Gemini (opcional, apagada de fábrica):** si eliges hablar con Gemini, mientras platican el audio de tu micrófono viaja cifrado a Google, que contesta con su voz. Incluye lo
  que se oiga alrededor, así que avisa a quien esté contigo. También recibe la hora, tu nombre si lo escribiste en tu perfil el clima y la batería si los preguntas, y si se pudo hacer lo que pediste. **No** recibe lo que
  Brooh aprendió de ti, tus recuerdos, tus documentos, las tareas y avisos que ya tienes guardados ni el nombre de la canción que suena. Con una clave gratis, Google puede usar el audio para mejorar sus productos y
  personas pueden revisarlo. Empieza cuando dices «Oye Brooh» o tocas su micrófono, y termina al despedirte, tras un minuto callados o a los 10 minutos. Brooh no guarda el audio; lo que se dijo
  queda escrito en tu conversación, en tu disco. Pide tu clave y 18 años o más.
- **«Oye Brooh»:** si activas Brooh IA y descargas su oído, el micrófono queda abierto para oír cuándo lo llamas. Te avisa la primera vez. Brooh
  revisa cada frase **en tu computadora**, solo en la memoria, y la borra al momento si no era para él. Nada se guarda ni se envía.
  Suelta el micrófono si bloqueas la computadora, en un juego a pantalla completa o tras 10 minutos sin usarla. Se apaga en Ajustes → Brooh IA o si le dices «ya no me escuches».
  Después de llamarlo, sigue oyendo unos minutos sin que repitas su nombre; puedes quitarlo en ese mismo lugar.
- **Lo que pasa en tu PC:** cuando tu pregunta tiene que ver, Brooh le dice al cerebro **de tu computadora** la hora, el nombre del programa que usas, la canción, tu
  sesión de enfoque o tus próximas entregas. No lee el contenido de tus ventanas, y el título solo si le preguntas qué estás viendo. Nada de esto va a la nube.
- **Tus programas:** Brooh lee los nombres de tus programas, juegos y carpetas del escritorio para reconocerlos cuando los pides. Se quedan en la memoria de tu
  computadora: no se guardan ni van a la nube.
- **El registro** (`brooh.log`): Brooh anota qué hizo y qué falló, en tu computadora y sin enviarlo a nadie. No escribe lo que dices, lo que platicas ni lo que ves. Si un
  archivo falla, el error puede decir su nombre. Guarda como máximo 1.5 MB y se borra desde Ajustes de Brooh IA → Tu PC.
- **Temas delicados:** si alguien habla de hacerse daño, Brooh muestra teléfonos de ayuda. No avisa a nadie ni sustituye a un profesional.
- **Lo que suena en tu computadora:** en Windows, mientras el micrófono está abierto, Brooh también oye lo que sale por las bocinas, solo para quitárselo a tu voz. Se
  queda en la memoria hasta 32 segundos y se borra solo: no se guarda, no se convierte en texto y no se envía a nadie.
- **Reconocer tu voz (opcional):** si se la enseñas, Brooh guarda unos números que describen cómo suenas. Los de tus últimas frases solo están en la memoria mientras Brooh está abierto. Es un dato biométrico: se queda **en tu
  computadora**, cifrado, y no se envía a nadie. El audio de las tres frases no se guarda. Lo borras con **Olvidar mi voz**. Sirve para no confundirte con otras
  personas, no como contraseña. Enséñale solo tu voz, o la de alguien que esté de acuerdo.
- **Acciones en tu PC:** Brooh puede abrir páginas, apps y carpetas, buscar, cambiar el volumen o la música
  cuando se lo pides. Para pausar o decirte qué estás viendo, le pregunta a Windows qué video o canción hay puesto; si no hay ninguno, lee el título de la
  ventana de adelante. No lo envía a la nube ni lo guarda en su registro; si se lo preguntas en el chat, la respuesta queda en tu historial, en tu computadora. Si le pides cerrar un programa, lo cierra sin forzarlo. Apagar la computadora y borrar archivos (temporales, papelera) **siempre pregunta antes**, igual que lo que no quedó claro,
  y lo que propone el cerebro solo se hace si tocas «Hacerlo». En la plática en vivo, lo sencillo, como abrir una página o cerrar una app, se hace al pedirlo. Para ver la memoria, Brooh lee la lista de
  programas abiertos y cuánta memoria usan; no la guarda ni la envía. Puedes apagar las acciones en los ajustes
  de Brooh IA → Privacidad.

## 4. Correo y Agenda (opcionales)
**Correo**

- Está **apagado** hasta que conectas tu Gmail en Ajustes → Correo con una contraseña de aplicación de Google.
- Brooh **solo lee**: abre tu bandeja en modo de solo lectura y pide quién escribe, el asunto y la hora de los
  correos importantes sin leer. No pide el contenido ni los adjuntos, y no marca, mueve, borra ni responde nada.
- Tu contraseña de aplicación da acceso a todo tu correo. Por eso se guarda **cifrada** (DPAPI de Windows o el
  Llavero de macOS) y solo se usa para hablar con Google, por una conexión cifrada.
- Los nombres y asuntos viven solo en memoria y no pasan por Brooh IA ni por otros servidores. En tu disco quedan tu
  dirección, la contraseña cifrada y los números de los correos que ya te avisó o quitaste.
- **Desconectar** borra todo eso de tu computadora. Para anular la contraseña, bórrala también en tu cuenta de Google.

**Agenda**

- Está **vacía** hasta que pegas el enlace de un calendario. Brooh lo lee cada 30 minutos, siempre por una conexión cifrada.
- Ese enlace es **secreto**: quien lo tenga puede ver tu calendario. Por eso se guarda **cifrado** y nunca se escribe en el
  registro. Brooh no pide la contraseña de tu universidad ni cambia nada en tu calendario.
- Los títulos y las fechas quedan en tu disco, para verlos sin internet. Si le preguntas por ellos a Brooh IA, te contesta desde tu computadora: no van a la nube ni a otros servidores.
- **Desconectar** borra el enlace y sus fechas de tu computadora; las hojas que creaste en la Libreta se quedan. Para anular
  el enlace, restablécelo en el sitio de tu calendario.

## 5. El escudo del modo enfoque
Mientras hay una sesión de enfoque, Brooh lee el **título de la ventana de adelante** (por ejemplo, el nombre
de la pestaña) para saber si es una distracción. Si lo es, te avisa y, si sigues ahí, cierra esa pestaña o
minimiza el juego. No guarda ni envía esos títulos. Puedes apagarlo en Ajustes → Modo enfoque →
«Cerrar distracciones».

## 6. Permisos que te puede pedir
- **Mac:** *Automatización* (para controlar la música y cerrar pestañas que distraen) y *Grabación de pantalla*
  (solo para la Captura inteligente). *Micrófono* solo si le hablas a Brooh IA. *Documentos* para guardar tu Libreta y
  lo que mandas del celular, y *Escritorio* para reconocer tus carpetas cuando pides abrirlas. Puedes quitarlos en
  Ajustes del Sistema → Privacidad y seguridad.
- **Windows:** ninguno especial (Windows muestra que Brooh usa el micrófono mientras le hablas, o todo el tiempo con «Oye Brooh»). Iniciar con Windows se puede apagar en Ajustes → General.

## 7. Archivos que conviertes o editas
Las herramientas PDF trabajan con copias en tu computadora y guardan el resultado donde tú elijas. Brooh no
modifica tus archivos originales.

## 8. Es una beta
Brooh está en fase beta: puede tener errores. Se ofrece **tal cual**, sin garantías. Guarda copia de los
archivos importantes antes de convertirlos o editarlos. Si encuentras un problema, repórtalo en
[GitHub Issues](https://github.com/AlanMartinezzzz/MyBrooh/issues).

## 9. Uso aceptable
Puedes usar Brooh para fines personales, de estudio o de trabajo. No lo uses para acceder a archivos o
cuentas que no te pertenecen.

## 10. Cambios a estas políticas
Si estas políticas cambian, la versión de arriba cambia y Brooh te las mostrará otra vez antes de arrancar.
Los cambios quedan registrados en el [registro de cambios](../CHANGELOG.md).
