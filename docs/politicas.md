# Políticas de Brooh

Versión de las políticas: **2026-12-17** · Aplica a Brooh 1.0 Beta 4 y posteriores.

Brooh es un asistente de escritorio gratuito y de código abierto. Este documento explica, en lenguaje claro,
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
| Avisos de versión nueva (se puede apagar en Ajustes) | GitHub (api.github.com) | Nada personal: solo pregunta cuál es la última versión |
| Brooh IA: descargar su cerebro (una vez) | Ollama (ollama.com) | Nada personal: solo la descarga del modelo |
| Brooh IA: descargar la voz natural (opcional, una vez) | GitHub y Hugging Face (Piper) | Nada personal: solo la descarga |
| Brooh IA: descargar el oído (opcional, una vez) | Hugging Face (Whisper) | Nada personal: solo la descarga |
| Modo juego (Windows) | GitHub (PresentMon de Intel) | Nada personal: solo la descarga del programa |

## 3. Brooh IA (opcional)
- Está **apagada** hasta que dices que sí. Si eliges «No, gracias», Brooh no descarga nada ni registra el atajo.
- Por defecto todo se procesa **en tu computadora** con Ollama. Tus conversaciones, tu perfil, tus recuerdos y el
  texto de tus documentos se guardan solo en `.brooh/ia`.
- La **nube** (Gemini de Google) solo se usa si pones tu propia clave. Antes de enviar algo, Brooh te avisa qué
  recibirá Google y te pide confirmar (puedes elegir «No volver a preguntar» o cambiarlo en Ajustes → Privacidad).
  Si un documento adjunto parece tener datos privados, te pregunta siempre antes de mandarlo.
  Antes de enviar, Brooh tapa correos, teléfonos, tarjetas y contraseñas; los reconoce por su forma, así que un
  nombre no se tapa. Lo que envías queda sujeto a los términos de Google: en el plan gratis, Google puede usarlo para
  mejorar sus productos y personas pueden revisarlo; con facturación no lo usa para entrenar, pero lo guarda hasta
  55 días para detectar abusos. Brooh no puede prometer que nadie lo verá. Cada respuesta indica si vino de tu PC (LOCAL) o de la nube (NUBE).
- Lo que parece privado (contraseñas, números de tarjeta, correos) lo responde tu PC cuando tiene cerebro.
- Tu clave se guarda **cifrada**: con DPAPI de Windows (solo tu usuario puede leerla) o en el Llavero de macOS.
  Nunca en texto plano.
- En «Lo que sé de ti» puedes ver, editar, exportar y borrar todo lo que Brooh IA guarda.
- **Tu voz:** si le hablas, Brooh graba solo mientras escucha (lo indica en pantalla) y la convierte en texto
  **en tu computadora** con Whisper. El audio no se guarda ni se envía. Lo que Brooh dice en voz alta se genera
  también en tu computadora.
- **Acciones en tu PC:** Brooh puede abrir páginas, apps y carpetas, buscar, cambiar el volumen o la música
  cuando se lo pides. Lo que cierra programas o borra archivos (temporales, papelera) **siempre pregunta antes**,
  y lo que propone el cerebro solo se hace si tocas «Hacerlo». Para ver la memoria, Brooh lee la lista de
  programas abiertos y cuánta memoria usan; no la guarda ni la envía. Puedes apagar las acciones en los ajustes
  de Brooh IA → Privacidad.

## 4. Correo (opcional)
- Está **apagado** hasta que conectas tu Gmail en Ajustes → Correo con una contraseña de aplicación de Google.
- Brooh **solo lee**: abre tu bandeja en modo de solo lectura y pide quién escribe, el asunto y la hora de los
  correos importantes sin leer. No pide el contenido ni los adjuntos, y no marca, mueve, borra ni responde nada.
- Tu contraseña de aplicación da acceso a todo tu correo. Por eso se guarda **cifrada** (DPAPI de Windows o el
  Llavero de macOS) y solo se usa para hablar con Google, por una conexión cifrada.
- Los nombres y asuntos viven solo en memoria y no pasan por Brooh IA ni por otros servidores. En tu disco quedan tu
  dirección, la contraseña cifrada y los números de los correos que ya te avisó o quitaste.
- **Desconectar** borra todo eso de tu computadora. Para anular la contraseña, bórrala también en tu cuenta de Google.

## 5. El escudo del modo enfoque
Mientras hay una sesión de enfoque, Brooh lee el **título de la ventana de adelante** (por ejemplo, el nombre
de la pestaña) para saber si es una distracción. Si lo es, te avisa y, si sigues ahí, cierra esa pestaña o
minimiza el juego. No guarda ni envía esos títulos. Puedes apagarlo en Ajustes → Modo enfoque →
«Cerrar distracciones».

## 6. Permisos que te puede pedir
- **Mac:** *Automatización* (para controlar la música y cerrar pestañas que distraen) y *Grabación de pantalla*
  (solo para la Captura inteligente). *Micrófono* solo si le hablas a Brooh IA. Puedes quitarlos en Ajustes del
  Sistema → Privacidad y seguridad.
- **Windows:** ninguno especial (Windows puede mostrar que Brooh usa el micrófono mientras le hablas). Iniciar con Windows se puede apagar en Ajustes → General.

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
