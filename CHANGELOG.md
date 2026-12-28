# Registro de cambios

Todos los cambios importantes de Brooh se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Corregido
- **Mac: ya se puede usar.** Ajustes, la Libreta, Del celular, la ventana de PDF y el chat no respondían a los clics ni dejaban soltar archivos: la ventana transparente del Mini Brooh se quedaba con ellos.
  La franja de Brooh, arriba de la pantalla, también tapaba lo que había debajo.
- **Mac: los cuadros del sistema ya no salen escondidos.** Al elegir un archivo o dar un permiso, el cuadro se abría detrás de Brooh y todo parecía trabado.
- **Mac: Brooh ya no se congela** con el panel de música abierto, en el modo enfoque ni al preguntar qué estás viendo.
- **Mac: Del celular abre al instante.** Antes podía congelar a Brooh más de 30 segundos al encenderse.
- **Mac: «revisa mi compu» solo propone cerrar apps.** Antes también ofrecía piezas de macOS y a veces usaba un nombre que macOS no conoce.
- **Apagar la música o el clima en Ajustes responde al instante.** Antes podía detener a Brooh más de un segundo.
- **Windows:** Brooh ya no se detiene casi un segundo, poco después de abrir, cuando la isla de música está encendida.
- **Mac: Captura.** El recorte aparece aunque estés en otra app, y si la foto falla Brooh regresa y lo dice. Después de actualizar, macOS vuelve a preguntar por el permiso en vez de quedarse con el de la copia vieja.
- **Mac: la Libreta y Del celular abren sin permiso de Documentos** y dicen cómo darlo. Del celular ya no necesita el permiso de Red local para mostrar su código.
- **Mac: la música.** «Pausa la música» le habla a la app que está sonando, y una radio sin duración ya no apaga la isla.
- **Mac: Brooh se hace a un lado** cuando ves un video o una presentación en pantalla completa.
- **Mac: «bloquea mi compu» la bloquea.** Antes solo apagaba la pantalla.
- **Mac:** tocar el ícono de la barra de menús ya no esconde a Brooh; el disco se mide bien; «Vaciar» la papelera se puede tocar; la IA reconoce tus apps aunque no le des permiso del Escritorio, y «cierra esta
  pestaña» cierra la de tu navegador aunque el chat esté al frente.

### Cambiado
- **Mac:** el ícono de `Brooh.app` ya no cambia con la apariencia. Cambiarlo rompía la firma de la app y macOS podía olvidar sus permisos.

### Seguridad
- Del celular rechaza también los archivos de Mac que ejecutan órdenes o instalan cosas (`.terminal`, `.scpt`, `.workflow`, `.pkg`, `.dmg` y otros), y Brooh nunca los abre.

## [1.0.0-beta.4] - 2026-12-24

El 2026-12-25 se volvieron a subir sus archivos con arreglos al abrir y al cerrar Brooh. Si la descargaste antes, descárgala otra vez:
como se llama igual, Brooh no te avisa.

### Agregado
- **Brooh IA se instala sola.** Dices **Sí, descargar todo** y Brooh baja Ollama, su cerebro, su oído y su voz. Antes te enseña cuánto pesa cada cosa y de dónde viene. Si se va el internet o cierras Brooh,
  sigue donde se quedó, y te avisa al terminar. Antes de instalar Ollama comprueba su firma; si no es la suya, lo borra. En Mac te guía para instalarlo.
- **Videos de ayuda.** Conecta tu Gmail y activa la nube, paso a paso y en menos de un minuto. Vienen dentro de Brooh, en **Ajustes → General**, y también están en la página web.
- **La maleta ya suena.** Al abrirse hace clic, cada cosa que Brooh saca toca una nota más alta y al guardarlas van bajando. Cada apariencia lo toca con su instrumento. Se apaga en
  **Ajustes → General → Sonidos**.
- **Dos hojas nuevas en el Manual.** «Qué puedes decirme», con ejemplos listos para decir, y «Si no te oigo». Pregúntale a Brooh IA cómo se hace algo y te abre la hoja correcta.
- **Una prueba para todo.** `probarTodo.bat` (en Mac, `probarTodo.command`) corre todas las pruebas a la vez y dice qué está bien y qué falló. Incluye una nueva que usa a Brooh sin orden,
  como alguien que toca todo.
- **Pausa y volumen para cualquier video o música.** «Pausa todo», «pausa la película», «sigue», «siguiente video» o «súbele al video» funcionan con YouTube, Netflix, Spotify y casi cualquier reproductor, en español y en inglés.
- **«¿Qué estoy viendo?»** Brooh te dice el video, la canción o la página que tienes puesta. La respuesta no va a la nube.
- **Primeros pasos.** Una lista que se abre al terminar el recorrido: tocas un renglón y Brooh te lleva a esa herramienta. Se marca sola cuando la usas y puedes volver desde el Manual, la
  bandeja o los comandos rápidos.
- **«Oye Brooh» desde el principio.** El asistente de Brooh IA tiene un paso nuevo, **Habla con Brooh**: un botón descarga su oído y su voz natural.
- **Elige tu micrófono.** En **Ajustes de Brooh IA → Voz → Su oído** decides con cuál te oye: el de la computadora, el de tus audífonos u otro. Vale para Brooh IA y para Gemini.
  Si lo desconectas, usa el de tu PC mientras vuelve.
- **Tu voz en cada micrófono.** Con **Reconocer tu voz**, se la enseñas una vez a Brooh con cada micrófono y cambias cuando quieras, sin volver a empezar. Si te falta alguno, te avisa.
- **¿Con quién quieres hablar?** En **Ajustes de Brooh IA → Voz** eliges entre **Brooh IA**, en tu PC, y **Gemini**, en vivo. Al hablar con Gemini, la luz de Brooh se vuelve morada.
- **Plática en vivo con Gemini, opcional.** Te contesta casi al momento, con su voz. Lo llamas igual, con «Oye Brooh», lo interrumpes al hablarle y se va con «adiós». También hace
  cosas en tu PC, con los mismos permisos. Viene apagada: pide tu clave y 18 años confirmados. Mientras dura, Google recibe lo que oye tu
  micrófono; tus tareas, tus avisos y lo que Brooh sabe de ti no se envían. Si falla la conexión o se acaba tu límite, sigue el Brooh de tu PC.
- **Brooh IA anota y te avisa.** «Anota que mañana entrego el ensayo de historia» lo guarda en tu Agenda; «recuérdame en 10 minutos sacar la ropa» te avisa a esa hora,
  también en No molestar. Si falta el día o la hora, te lo pregunta. También contesta «¿qué tengo para mañana?», «¿cuándo es mi examen?» y «¿cuántos días faltan para…?».
- **Mejor memoria.** Brooh recuerda tu nombre, tu carrera, tus gustos y tus exámenes si los cuentas al platicar, y puede volver a pláticas anteriores. No guarda salud, dinero ni
  contraseñas si no se lo pides. Se ve, se borra y se apaga en **Lo que sé de ti → Recuerdos**, y nada de eso va a la nube.
- **El cerebro Mini responde mejor.** Tiene sus propias instrucciones, más cortas, y ya no repite tu nombre ni frases de ejemplo.
- **Varias órdenes en una frase.** «Sube el volumen y pon música», «abre Word y Excel».
- **Más cosas que hace al instante.** Batería, clima, qué canción suena, minimizar todo, y apagar, reiniciar o suspender la PC, que siempre pregunta antes.
- **Nota cuando algo no era para él.** Ignora frases dichas a otra persona y letras al azar. Si algo no se entiende, suele pedirte que lo repitas.
- **Te explica cómo usarlo.** «¿Cómo conecto mi correo?» o «¿cómo te cambio de lugar?» se contestan con su manual.
- **«Oye Brooh».** Di «Oye Brooh» y Brooh aparece escuchándote, sin tocar nada. También de corrido: «Oye Brooh, abre
  YouTube». Funciona siempre que tengas Brooh IA activada y su oído descargado, y te avisa la primera vez que escucha. Se apaga en
  Ajustes → Brooh IA. Tu voz no sale de tu PC, y lo que no es para Brooh no se guarda. Descansa si bloqueas la PC, en un juego o tras 10
  minutos sin usarla.
- **Despídete como te salga.** «Adiós», «nos vemos», «ya me voy a dormir», «cállate», «bye», «see you later»: Brooh se va y no contesta hasta que lo llames.
- **Todos los ajustes de Brooh IA, también en Ajustes.** La sección **Brooh IA** tiene arriba el interruptor de «Oye Brooh» y debajo cerebro, nube, voz,
  tu PC, privacidad y lo que sabe de ti.
- **Háblale en español o en inglés.** Brooh nota el idioma en cada frase, te contesta en el mismo y también hace las órdenes en inglés: «open YouTube», «turn down
  the volume», «start a focus session».
- **Una personalidad más viva.** Brooh IA platica como un compañero de la universidad, con humor. Si algo es serio, deja las bromas. Si alguien
  habla de hacerse daño, contesta siempre con a quién llamar, sin dejárselo al cerebro.
- **Sabe qué estás haciendo cuando sirve.** Si preguntas por tu tarea, la canción o tu sesión de enfoque, el cerebro de tu PC lo sabe. Eso no va a la nube.
- **Adivina qué app quieres.** Brooh compara cómo suena lo que dijiste con tus programas, tus juegos y las carpetas de tu escritorio: «blog de notas» abre
  el Bloc de notas y «estim», Steam. Si se parece poco, pregunta antes. Con el cerebro de tu PC también entiende descripciones, como «el juego de los carritos».
- **Interrumpe a Brooh cuando quieras.** Si te equivocaste, corrígete aunque esté pensando o hablando: «no, espera, mejor abre Spotify». Se calla al
  reconocer tu voz y atiende lo nuevo; con «espera» o «para», solo se calla. Si era su eco, un ruido u otra persona, sigue hablando sin cortarse. Funciona con «Oye Brooh» encendido.
- **Cuentas al instante.** «¿Cuánto es 17 por 24?» se contesta sin esperar al cerebro. También porcentajes y números dichos con palabras.
- **Brooh te contesta desde su lugar.** Mientras espera tiene sus ojos de siempre. Al hablarle se vuelven un
  enjambre con una corona que sigue la voz, con el color de cada apariencia. Dormido sale a su lado; despierto, dentro de su pantalla. Lees lo que entendió y lo que va diciendo, sin que se abra el chat. El globito lleva la
  plática al chat, o dile «vamos al chat». La × termina la plática y le regresa sus ojos; sigue ahí para cuando lo llames. Si algo necesita tu permiso, aparecen **Sí** y **No** ahí mismo. Si oye mal una palabra, busca la que suena
  igual, y piensa las cuentas aunque digas los números con palabras. Un ruidito después de llamarlo no lo hace dejar de
  escuchar, y si no te entiende te pide que lo repitas.
- **Platica sin repetir «Oye Brooh».** Lo llamas una vez y siguen platicando. El aro de luz completo te dice que te oye. Se corta con la ×,
  si te despides o tras un rato callados. Al acercar el mouse, un micrófono deja hablarle sin llamarlo.
- **Que solo te haga caso a ti.** Lee tres frases y Brooh aprende tu voz: la televisión, la música y otras personas dejan de contar.
  Es opcional (≈ 27 MB) y lo que guarda son números cifrados en tu PC, nunca el audio.
- **Pídele sus herramientas hablando.** «Quiero mandar una foto a la computadora», «pasa una imagen a PDF», «qué tareas tengo para mañana»:
  abre Del celular, PDF, Libreta, Agenda, Correo, Respirar o el Manual, y te dice cómo se usa.
- **Música, juegos y sus opciones con la voz.** «Pon música», «pon la canción…», «otra canción», «juega Rocket League», «dale clic a Steam»,
  «no me molestes», «ponte a la izquierda». Encuentra tus juegos de Steam y Epic aunque no tengan ícono.
- **Brooh IA contesta mucho más rápido cuando le hablas**, y en una o dos frases cortas. Empieza a entenderte mientras terminas
  de hablar y prepara su respuesta desde que oye «Oye Brooh». Con la PC enchufada y una tarjeta gráfica donde quepa, su
  cerebro se queda listo; en un juego lo suelta para dejarle la memoria. Con el oído preciso, te entiende en menos de medio segundo.
- **Agenda.** Un calendario del mes con tus tareas de la Libreta y las fechas de tu universidad. Conecta Google Classroom,
  Teams, Moodle, Canvas o Blackboard pegando el enlace de su calendario; Brooh lo lee cada 30 minutos, sin tu contraseña y sin
  cambiar nada allá. Toca una fecha y se vuelve una hoja de tu Libreta. Ábrela desde la Libreta o con los comandos rápidos.
- **Brooh te avisa de tareas nuevas** que aparecen en los calendarios que conectaste.
- **El correo también trae los avisos de Classroom y Teams**, aunque Gmail no los marque como importantes.
- **Brooh te avisa de tus entregas.** Si una tarea de la Libreta o de la Agenda tiene fecha, te lo recuerda un día antes y el mismo día. Al
  tocar el aviso se abre la tarea. Si no lo tocas, lo repite una vez desde las 5 de la tarde. Espera si estás en enfoque, en
  pantalla completa o con No molestar. Se apaga en **Ajustes → Islas → Avisarme de mis entregas**.
- **Créditos y licencias** en Ajustes → Acerca de Brooh: de dónde vienen el clima, las monedas, las letras, las voces y
  las librerías. Los textos completos viajan con Brooh.
- La isla Hoy dice de dónde viene el clima, y al tocarlo abre Open-Meteo.
- Las casillas y opciones de Brooh IA se distinguen bien cuando están marcadas.
- La guía de la clave de Google sigue los pasos de diciembre de 2026: si ya te creó una clave, úsala; una nueva puede tardar un minuto.
- **La nube de Brooh IA pide confirmar que tienes 18 años o más**, como exige Google. Si ya tenías tu clave, márcalo en
  Ajustes de Brooh IA → Nube. Mientras tanto responde tu PC.
- **Una voz mucho mejor para Brooh IA.** La voz natural es nueva: suena como una persona, trae diez voces y ahora también
  puede usarse en Mac. Al descargarla (123 MB, opcional) oyes a Alma y a Leo y eliges; las demás están en Ajustes de Brooh IA →
  Voz → **Quién habla**. La voz anterior se borra sola para no ocupar espacio.
- **Dice bien los números.** Horas, fechas, precios, porcentajes, grados y gigas se leen como los diría una persona:
  «3:45 p. m.» suena «tres cuarenta y cinco de la tarde».
- **Oído preciso.** En Ajustes de Brooh IA → Voz puedes descargar un segundo oído (Parakeet v3, 466 MB). Entiende mejor,
  también de lejos, y más rápido. Detecta por su cuenta si hablas español o inglés. Si lo borras, Brooh vuelve al de siempre.
- **Brooh llega a su costado con la maleta.** Al abrir, saluda en el centro y se para junto a su orilla. Desde ahí lanza sus
  cosas: primero encaja su lugar y luego cada isla se engancha a la anterior, hasta armar la pieza completa. En la izquierda
  todo ocurre en espejo. Al salir la desarma al revés.
- **Brooh se muda.** Al cambiar su lugar en Ajustes va al nuevo con su maleta y saca todo ahí. Se apaga con «Saludo de Brooh».
- **Sus ojos bailan con tu música**, arriba y en los costados. Dormido y con una canción, sus ojos bailan según lo que suena, y en
  vez de z salen notas. Hay doce pasos, tres por tipo de música, y los va cambiando durante la canción: con la tranquila se
  mece y sueña, con la urbana cabecea y guiña, con el pop brinca y da vueltas, y con la electrónica se mueve como robot.
  Al pausar vuelve a dormir tranquilo.
- **Volumen en el control remoto.** Estándar en un costado trae dos botones para subir y bajar el volumen, encima del medidor.
- **Brooh en un costado.** En Ajustes → Apariencia → Lugar de Brooh eliges Arriba, Izquierda o Derecha. En un costado
  duerme junto con sus islas en una sola pieza delgada, distinta en cada apariencia: una máquina de arcade en Original, un
  control remoto en Estándar, un reloj de pulsera en Relieve, un reloj de péndulo en Analógico, un farol de plata en
  Abismo y un pilar tallado en Ruinas. Cada una se mueve a su manera: la palanca juega, el segundero avanza, la portada
  es la pesa del péndulo y se balancea con tu música, el farol se mece. Si guardas una isla, la pieza se acorta. Se abre como un cajón que sale de la orilla y lo arrastras hacia arriba o abajo. Todo va
  parado: las islas crecen a lo alto con sus tres vistas (Poco, Normal y Mucho), el selector de vistas sale a su lado y la
  pantalla despierta lleva los botones en una columna. Nada se encima: si no caben todas las islas, las demás bajan de
  vista. Respeta la barra de tareas y el Dock. El cambio se aplica al momento.
- **Una luz propia en cada apariencia.** La luz de la orilla de abajo, que solo tenía Original, ahora la llevan todas en
  Brooh, sus islas y su pantalla, hecha a su manera: el canto encendido del vidrio en Estándar, una fila de LED en
  Relieve, el dial de la radio en Analógico, un rombo con hilos de luz en Abismo y una grieta dorada en Ruinas. Respira
  despacio y se aviva con la música.
- **Islas con luz viva.** Toda la orilla de cada isla se enciende suave, y su luz de abajo alumbra más y se mueve: un
  destello que recorre la tira en Original, dos reflejos que se cruzan en Estándar, LED que se prenden en ola en Relieve, una
  aguja que busca estaciones en Analógico, plancton que sube en Abismo y energía con chispas en Ruinas. El movimiento pasa
  de una isla a la siguiente, también por Brooh dormido, y con la música se aviva. Las sombras se apagan sin escalones.
- **Una señal para tu mouse en cada apariencia.** Con Brooh despierto, algo hecho de lo mismo que él va pegado a tu mouse:
  una cruceta que se prende hacia donde vas en Original, puntos de luz que se prenden en el vidrio de Estándar, teclitas
  que se levantan del material en Relieve, un cuadrito de enfoque en Analógico, una estela de luz en Abismo y un sello de oro que gira en Ruinas.
  Se apaga si dejas quieto el mouse.
- **Lugar de la barra de FPS.** En Ajustes → Islas, con el modo juego prendido, eliges arriba o abajo e izquierda,
  centro o derecha.
- **Resumen de la partida.** Al dejar un juego, Brooh dice los FPS de promedio y hasta cuánto bajaron. Si jugabas en
  pantalla completa exclusiva, donde Windows no deja ver la barra, te avisa una vez que uses Sin bordes.
- **Islas con Brooh enrollado.** En Ajustes → Personalizar islas eliges qué islas se quedan a la vista aunque Brooh
  esté enrollado; por ejemplo, solo la música.
- **Volumen en la isla grande de música.** El tamaño Mucho trae bocinita y barrita de volumen a la vista.
- **Brooh platica.** De vez en cuando dice una frase corta según la hora o la música, y a veces te saluda al
  despertar. Se apaga con «Brooh habla» y nunca sale con No molestar ni en pantalla completa.
- **Dónde vive Brooh.** Al terminar el recorrido, Brooh se queda unos segundos y te dice dónde vive. Dormido, una
  flechita debajo de él dice «Acerca el mouse aquí» hasta que lo despiertas por primera vez; entonces te felicita.
- **Del celular.** En lugar de la Repisa: escanea el código de la ventana con la cámara de tu celular y elige
  fotos o archivos; llegan al instante a `Documentos/Brooh/Del celular`. Desde ahí los arrastras a otra app, los unes en
  un PDF, los mandas a la Libreta o, si te equivocaste, la ✕ los manda a la papelera. Las fotos del iPhone, que
  llegan con un código como nombre, se llaman «Foto día-mes hora». Mientras no llega nada, la ventana explica en tres
  pasos cómo se usa; después, **Cómo funciona** los vuelve a mostrar. Va solo por tu red, con un código nuevo cada vez, y se apaga al cerrar la ventana o
  tras 10 minutos sin uso. Solo recibe (nadie puede ver tu compu desde el celular), hasta 50 MB por archivo, y nunca
  acepta programas.
- **Tu personaje baila.** Brooh reconoce el estilo de la canción por su tempo y su bombo (tranquila, urbana, pop o
  electrónica) y tu personaje baila distinto en cada uno, al ritmo. Brooh enrollado también siente la música.
- **Brooh siente los bajos.** En Windows escucha lo que suena por tus bocinas y mide solo los graves: todo late con
  el bombo, y con cada uno sale una onda suave del borde de Brooh, de sus islas y de sus ventanas. En la isla de
  música, una bocinita empuja con los bajos en lugar de las barritas. No graba nada.
- **Libreta: temas.** Debajo de Tareas y Apuntes, los temas de la materia filtran la lista con una luz que se desliza.
  Lo nuevo se crea en el tema que ves, y **+ Tema nuevo** crea uno. La lista entra deslizándose al cambiar.
- **Libreta: dónde escribir.** Una hoja vacía dice en gris «Escribe aquí el título», dónde va el texto y que con un lápiz
  o una tableta se escribe a mano con la Pluma.
- **Libreta: Tareas y Apuntes.** Cada materia separa lo que se entrega, en «Por entregar» y «Entregadas», de lo que se
  estudia, ordenado por tema. Las hojas que ya existían se acomodan solas, sin mover archivos.
- **Libreta: Repasar.** En un apunte, cada renglón que termina en «?» y el de abajo forman una tarjeta. Las que no sabías
  vuelven a salir, y la próxima vez salen primero las que menos has sabido.
- **Libreta: más opciones.** Cursiva, tachado, resaltar, fecha de hoy, Abrir tarea, Guardar PDF donde quieras y Ver carpeta.
- **Fijar ventanas.** La chincheta de Ajustes, Manual, Libreta y la bienvenida decide si la ventana se queda encima de todo
  o se comporta como una normal. Cada una lo recuerda.
- **Mandar tareas a la Libreta.** Al soltar un archivo sobre Brooh aparece el lugar Libreta, junto a PDF. También
  se pegan archivos copiados con Ctrl + V.
- **Actualizar con un clic.** Cuando hay una versión nueva, **Ajustes → Acerca de Brooh → Actualizar** la descarga,
  comprueba que traiga la firma oficial de Brooh, cambia la carpeta y vuelve a abrir Brooh. Si algo falla, la versión
  anterior se queda como estaba. Un `.zip` sin firma, con la firma de otra versión o que intente escribir fuera de su
  carpeta no se instala. Quien tenga la Beta 3 o anterior descarga a mano una última vez.
- **Cuándo ves tus islas.** En la bienvenida y en Ajustes → Islas: **Siempre** a la vista o **Al acercar el mouse**,
  guardadas en rayitas que salen al llevar el mouse a la parte de arriba.
- **Prueba de ataque** (`prueba_seguridad.py`): enlaces, PowerShell, AppleScript, archivos comprimidos, programas,
  órdenes escondidas, ajustes dañados y la clave de Gemini.
- **Tus cosas de Google en la bienvenida.** Un paso nuevo para elegir **Correo de Gmail** y **Nube de Brooh IA**. Al
  terminar el recorrido, Brooh abre la conexión de cada una con su guía, sin tener que buscarlas después.
- **Brooh te llama como prefieras.** En la bienvenida hay un paso nuevo, «¿Cómo te llamo?»: señor, señora o solo tu
  nombre. Se cambia en **Ajustes → General → Cómo te llamo**.
- **«Mi PC» e «Investigar» en Brooh IA.** Un interruptor junto al cuadro de escribir. **Mi PC** usa solo el cerebro de
  tu computadora, no sale a internet y puede hacer cosas en ella. **Investigar** busca en internet cualquier pregunta y
  usa la nube si tienes clave, pero nunca toca tu PC. Si en Investigar le hablas de tu computadora («¿por qué se
  calienta mi compu?», «baja el brillo»), cambia solo a Mi PC y te avisa.
- **Doctor de tu PC.** «¿Por qué va lenta mi compu?» revisa el procesador, la memoria, los programas que se abren solos,
  el disco y los días sin reiniciar. Explica cada cosa en una línea y pone un botón para arreglarla: cerrar el
  programa, quitarlo del inicio (como en el Administrador de tareas, se puede volver a activar) o ver qué liberar.
- **Brooh te avisa de tu PC.** Cada minuto mide la memoria y el procesador. Si pasan del 90 % durante 3 minutos
  seguidos, dice «Tu PC va lenta. Toca aquí y la reviso» y, al tocarlo, abre el doctor. Cada 30 minutos mira además
  el disco (avisa con menos del 10 % libre y ofrece liberar espacio) y, en Windows, los programas que se abren solos
  (avisa cuando aparece uno nuevo). Un aviso cada 30 minutos como mucho y nunca con No molestar, en un enfoque o con
  algo en pantalla completa. Se apaga en **Ajustes → Islas → Avisarme de mi PC**.
- **Bienvenida de Brooh IA que se toca.** La primera vez que abres el chat dice «Esto puedo hacer en tu Windows» (o
  «en tu Mac») con seis botones que lo hacen de verdad: revisar la PC, lo que se abre solo (en Mac, los ajustes del
  wifi), modo oscuro, resumir lo copiado, investigar y enfoque de 25 minutos. Debajo eliges cuándo te pregunta y ves
  en una línea qué sale de tu PC. «¿Qué puedes hacer?» muestra los mismos botones en la conversación, al instante.
- **Tú eliges cuándo te pregunta.** En **Ajustes de Brooh IA → Privacidad → Antes de hacer algo en tu PC**: Preguntar
  siempre, Solo lo que cierra o cambia (recomendado) o No preguntar. Aun sin preguntar, lo que propone el cerebro
  pregunta si la conversación tiene documentos, y vaciar la papelera o borrar algo siempre lo confirmas tú.
- **Tus datos van tapados a la nube.** Antes de mandar algo a Gemini, Brooh cambia correos, teléfonos, tarjetas y
  contraseñas por «[correo]», «[teléfono]», «[tarjeta]» y «[contraseña]». El aviso de la nube enseña cómo va tu mensaje
  y explica que, con la clave gratis, Google puede guardarlo y una persona podría leerlo.
- **Brooh habla mientras escribe.** Cuando responde con voz, dice cada frase en cuanto la escribe, sin esperar al final.
  Prepara la siguiente mientras suena la anterior, y si la frase es larga empieza desde la primera coma. Con **Esc** se calla.
- **Más cosas en tu PC:** cerrar un programa, quitarlo del inicio, subir o bajar el brillo, modo oscuro o claro y abrir
  los ajustes del sistema (wifi, bluetooth, pantalla, sonido, almacenamiento, actualizaciones y más).
- **El cerebro de tu PC usa herramientas.** En **Mi PC** entiende lo que pides con tus palabras («la pantalla me
  lastima los ojos», «ya no quiero que Discord se abra solo») y propone la acción con un botón. Nada se hace sin tu toque.
- **Brooh IA busca en internet lo que no sabe.** Las noticias y los datos de hoy los busca por su cuenta en Google Noticias
  y Wikipedia (el tipo de cambio, en ExchangeRate-API), responde con eso y deja los enlaces debajo, en «De internet».
  También busca si su cerebro dice que no sabe o si él mismo lo pide. Nunca busca con «Solo mi PC», con lo que parece
  privado ni con tus documentos. Se apaga en **Ajustes → Privacidad → Buscar en internet lo que no sé**.
- **Sin cerebro también ayuda:** si aún no preparas uno, Brooh IA te enseña lo que encuentra en internet.
- **Botón de todas las herramientas** (cuatro cuadritos) al inicio de la barra: abre los comandos rápidos con el mouse.
- **Comandos rápidos con fichas.** Vacíos, enseñan las herramientas en grande y cómo va cada una: el tiempo que le falta
  al enfoque, lo que hay en la Repisa o si falta conectar Gmail. Debajo, lo que te sirve **ahora** según lo que copiaste:
  abrir en PDF, resumirlo o guardarlo en la Repisa. Las flechas se mueven como en una cuadrícula.
- `Brooh/internet.py`: las búsquedas de Brooh IA, con sus pruebas en `prueba_basica.py`.
- **Cada apariencia tiene su propio aparato.** Brooh dormido ya no es el mismo mando en otro color:
  - **Original:** una consola portátil. Sus lados azules se separan al acercarte, al despertar y con tu música.
  - **Estándar:** el mando clásico.
  - **Relieve:** un control esculpido, con su perilla y sus teclas.
  - **Analógico:** una radio de tela y aluminio, con correa de cuero. Sus ojos brillan a través de la tela y su perilla
    naranja gira con tu música.
  - **Abismo:** un bicho bolita agarrado de la orilla. Duerme dentro de su caparazón; al acercarte sube la visera y
    entreabre los ojos. Con tu música mueve las placas, las antenas y las patas.
  - **Ruinas:** un guardián de piedra con glifos de oro que se encienden.
- **Apariencia Original, la predeterminada.** Negro mate y azul, como una cocina moderna: muebles lisos y una tira de luz
  debajo de cada pieza. Despierto es una tarjeta que flota. Los personajes llevan audífonos. Quien ya usa Brooh conserva su apariencia.
- **Comandos rápidos.** Ctrl + Shift + Espacio abre una cápsula desde cualquier app: escribe un par de letras y Enter. También
  entiende órdenes como «abre YouTube»; lo demás se lo pregunta a Brooh IA. Se quita con Esc o un clic afuera y cerrada no
  gasta procesador. La lista completa está en **Ajustes → Comandos**, y las teclas en el Manual.
- `Brooh/prueba_comandos.py`: los comandos, su tecla y su sección en Ajustes.
- **Cuadros de Brooh.** Las preguntas y los avisos ya no son ventanas de Windows: tienen el estilo de tu apariencia y Brooh
  se asoma por arriba. Mira lo que escribes, cierra los ojos con tu contraseña, se preocupa si vas a borrar algo y sonríe al
  aceptar. Se adaptan a su contenido. Al borrar, Enter ya no acepta: empieza en Cancelar.
- **Libreta.** Tus apuntes y tareas, ordenados por materia y tema. Escribe con el teclado o a mano con pluma, marcador y
  goma, con la presión de tu lápiz. Suelta una tarea y Brooh propone dónde guardarla; si lo corriges, aprende. Si es un PDF
  o una foto, escribes encima. **Preparar entrega** hace el PDF y marca la tarea como entregada. Todo queda en carpetas
  normales dentro de `Documentos/Brooh/Libreta`. Botón nuevo en la barra.
- **Herramientas de la Libreta:**
  - Barra nueva con dibujos: el útil en uso se abre, dice su nombre y debajo aparecen solo sus opciones.
  - La pluma, el marcador y la goma recuerdan cada uno su grosor, y los dos primeros también su tinta. Hay 6 tintas para cada uno.
  - **Figuras perfectas:** dibuja una línea, un círculo, un triángulo o un cuadro y deja quieta la pluma un momento.
  - **Lazo:** encierra trazos para moverlos, cambiarles el color o borrarlos.
  - Rehacer, zoom con Ctrl y la rueda, y arrastrar la hoja con la rueda presionada.
  - Títulos, listas y pendientes que se marcan al tocarlos. También salen al escribir `# `, `- ` o `[] `.
  - Las listas de la izquierda se esconden para ver solo la hoja.
- **Ampliar ventanas.** Ajustes, Manual, Libreta y la bienvenida tienen un botón junto a la ✕ que las lleva a toda la
  pantalla, sin tapar a Brooh. También con F11 o doble clic arriba. En la Libreta, el espacio extra es para la hoja.
- **Brooh en persona.** Al abrir la app, Brooh llega brincando con su maleta y te saluda por tu nombre: su pantallita,
  sus ojos y dos puñitos redondos, con los colores de tu apariencia. Luego se va a su lugar. Al apagarlo con ⏻ sale y se despide. Un clic sobre él se
  salta el saludo. Se apaga en **Ajustes → General → Saludo de Brooh**.
- **La maleta de Brooh.** Al entrar la abre, mete el puñito y pone sus islas una por una en su lugar. Al salir las guarda
  junto con la consola donde viven sus ojos, te dice adiós y se va brincando con ella. Es del color de tu apariencia.
- **Brooh habla como en un juego retro.** El saludo, la despedida y sus mensajes de cada día salen en una caja de diálogo
  que se escribe letra por letra, debajo de él. Los mensajes largos usan hasta tres renglones en lugar de cortarse.
- **Brooh te enseña como en un juego retro.** La primera vez, después de saludar, consigue cada herramienta, la levanta
  con sus puñitos y la guarda en su mochila. Te la explica en una caja de diálogo que se escribe letra por letra, con
  su demo al lado y sonidos de consola. Se suman la Repisa y la Libreta.
- **Sus ojos viajan contigo.** Cuando abres una ventanilla, Brooh salta hasta ella y arriba se queda sin ojos; al cerrarla
  regresa a su lugar y los abre. En su propia pantalla, los ojos van del centro al título de la opción que eliges.
- **Tu personaje se estira por toda la pantalla.** Agárralo y llévalo a donde quieras: su hilo lo sigue y al soltarlo
  regresa a su ventanilla. Se mueve con más cuadros por segundo.
- **Cada apariencia es un lugar.** Detrás del texto, Estándar tiene un reflejo de cristal; Relieve, una lámpara que se pasea;
  Analógico, el dial de una radio con su luz tibia y una aguja que busca emisora; Abismo, una caverna con rayos y rocas; Ruinas, sol, lianas y
  hojas que caen.
- **Los personajes se visten para cada apariencia:** tallados en Relieve, con una radio de bolsillo en Analógico, con capa y una lucecita en
  Abismo, y con musgo y un brote en Ruinas. Conservan su forma y sus movimientos.
- **Los FPS al jugar ocupan menos:** una línea delgada y traslúcida, con las letras y colores de tu apariencia. Solo se
  destaca lo que va mal.
- Cuatro sonidos nuevos: entrar, viajar, saludar y despedirse. Respetan Sonidos y No molestar.
- **Correo (opcional).** Conecta tu Gmail y Brooh te enseña solo lo importante sin leer; el spam, las promociones y lo
  demás no se muestran. Cuando llega algo, tu personaje sale con un sobre, lo abre y te dice quién escribe: tócalo y se
  abre en Gmail. Botón nuevo (sobre) en la barra y 3 pasos en **Ajustes → Correo**, con una
  guía paso a paso dentro del Manual de Brooh, sin salir a una página. Solo lee: no marca, mueve,
  borra ni responde nada. La contraseña de aplicación se guarda cifrada (DPAPI o Llavero).
- `Brooh/prueba_correo.py`: comprueba el correo con un servidor de mentira y que solo se manden órdenes de lectura.
- **Repisa.** Arrastra archivos, fotos, texto o enlaces sobre Brooh y él los cuida; después los arrastras desde su
  pantalla a otra app. Botón nuevo (carpeta) en la barra. Si el archivo también sirve para PDF, al arrastrarlo
  eliges la mitad: **Guardar** o **Herramientas PDF**. Solo recuerda dónde está cada archivo: no lo mueve, copia ni borra.
- **Mini Brooh en las ventanillas** (Herramientas PDF, Brooh IA, Ajustes y Manual). Pasea por todo el borde, se
  cuelga de un hilo de luz, se puede agarrar con el mouse y siempre vuelve a su lugar. Sale uno solo a la vez: en la
  primera ventanilla que abriste; si la cierras, pasa a la siguiente. Toma los colores de tu
  estilo y se apaga en **Ajustes → Apariencia → Mini Brooh**.
- **Siete personajes para pasear por las ventanillas:** Brooh, Araña, Píxel, Fantasma, Mochi, Ninja y Robotito. Se
  eligen en **Ajustes → Apariencia**, debajo de Mini Brooh, y cambian al momento. Cada uno trepa a su manera y tiene su
  habilidad: hilo de luz, seda, teletransporte, atravesar la ventanilla, estirarse, gancho con cuerda y volar.
- **Personajes en píxeles:** cuadritos planos, nítidos a cualquier tamaño, con un color propio para cada uno (Brooh y el
  Fantasma toman el de tu estilo). Voltean hacia donde caminan y hacia el mouse, se ven de espaldas al girar, rebotan al
  caer y levantan polvo. Cuando están parados saltan, giran, miran alrededor, saludan o se duermen.
- **Tamaño del mini Brooh** (Chico, Normal o Grande) en **Ajustes → Apariencia**, y un selector más grande con el
  nombre de cada personaje.
- **Ventanas que se ajustan:** Ajustes, Manual, Herramientas PDF, Brooh IA y la bienvenida se estiran desde cualquier
  orilla o esquina, en Windows y en Mac. En Ajustes, Manual y la bienvenida el contenido crece con la ventana, y un
  doble clic arriba la agranda o la regresa a su tamaño. Cada una recuerda el tamaño que le diste.
- `Brooh/prueba_herramientas.py`: los útiles de la Libreta y ampliar su ventana.
- `Brooh/prueba_mini_y_repisa.py`: comprobación automática de las dos funciones.
- `Brooh/prueba_ventanas.py` (ventanas, personajes y los seis estilos) y `.github/workflows/probar.yml`, que corre
  las pruebas en Windows y en Mac al subir cambios.
- `Brooh/prueba_basica.py`: comprobación automática de privacidad, ajustes, PDF, órdenes y distracciones.
- **Página web de Brooh** (`web/`, publicada con GitHub Pages por `.github/workflows/pagina.yml`). Detecta si
  usas Windows o Mac y ofrece tu versión primero; el botón de descarga siempre apunta a la versión más nueva
  publicada en GitHub (incluidas las beta), sin editar la página.
  - El inicio es **Brooh por dentro**: Brooh despierto, con las proporciones, la franja de cristal y los
    íconos reales de su barra (PDF, enfoque, captura, IA, ajustes y apagar). Llega dormido y despierta,
    parpadea solo, sonríe si lo tocas y te sigue con la mirada. Al bajar se ladea y se abre en cinco capas
    (cristal, ojos, herramientas, islas y cuerpo) y sus herramientas se encienden una por una; al subir se
    vuelve a armar. El texto cambia en tres capítulos, que también se pueden elegir abajo.
  - Nueva sección **Así se ve en tu computadora**: capturas reales de Brooh (herramientas PDF, Brooh IA,
    Ajustes y Apariencia) que cambian solas, con una barrita de tiempo; se pausa con el mouse y se maneja con
    las flechas del teclado.
  - **Qué hace** con demostraciones animadas: archivos que se vuelven PDF, una charla de Brooh IA que se
    escribe sola, islas que se estiran, el reloj del modo enfoque, los medidores del modo juego y una captura
    que se escanea y se traduce.
  - Sección **Los estilos** con capturas reales de Brooh despierto y dormido en cada uno de los cinco estilos.
  - Nueva sección **Descarga** que dice exactamente qué bajas: el tamaño real del .zip (se lee de GitHub), qué
    trae, y lo opcional que Brooh puede descargar después (voz, oído, cerebro de la IA y Ollama) con barras a
    escala. Los tres pasos de instalación están unidos por una línea que se dibuja.
  - Tabla de requisitos de Brooh IA actualizada con los cuatro cerebros reales (Mini, Ligero, Estándar y Pro).
  - Barra de arriba en tres columnas, títulos con letra Instrument Serif e íconos de línea en lugar de emojis.
    Sin librerías.
- **README más profesional:** sin emojis, con capturas reales de la app (`docs/img/`), tabla de instalación,
  cuánto se descarga y requisitos en tabla.
- **Brooh IA con charlas recientes** a la izquierda (como un chat normal en pequeño), botón **Nueva charla**.
  El botón de tres rayitas la esconde o muestra.
- **Recorrido de bienvenida** con demos animadas; se puede saltar y repetir desde el Manual o la bandeja.
- **Ayuda «?»** en las pantallas de Brooh: un botón pequeño y gris junto a la ✕, para no estorbar. Si dejas el
  mouse encima medio segundo, muestra una demo animada de cómo funciona; al tocarlo abre el Manual en esa página.
- **Hadita de luz**: cuando Brooh está libre y no lo usas un rato, algo lo distrae, lo sigue con la mirada y te sonríe.
- **Avisos de versión nueva.** Una vez al día Brooh mira la lista oficial de versiones en GitHub y te avisa con una
  burbuja. Nunca descarga ni instala nada solo. En **Ajustes → Acerca de Brooh**: interruptor para apagarlo,
  **Buscar actualizaciones** y **Ver versiones y novedades**.
- **Módulo de seguridad** (`Brooh/seguridad.py`), `SECURITY.md`, [`docs/seguridad.md`](docs/seguridad.md),
  página «Seguridad» en el Manual y botón **Seguridad de Brooh** en Ajustes.
- Cada versión publicada incluye un archivo `.sha256` por cada `.zip` para comprobar la descarga.
- `.github/dependabot.yml`: avisos semanales de dependencias y acciones desactualizadas.

- **Traducir en la captura inteligente.** Nuevo botón **Traducir**: lee el texto del recorte y lo cambia por su
  traducción (inglés↔español) **en la misma imagen**, en su lugar, como si la pantalla estuviera en tu idioma.
  - Traduce **por párrafos**: junta los renglones de un mismo bloque y traduce el párrafo completo, así las
    frases quedan con buena gramática aunque en la imagen estén partidas en varios renglones.
  - Si el lector confundió una letra («tine» en vez de «line»), el traductor la corrige por el contexto antes de
    traducir. Las traducciones al español son en español neutro y natural, tratan de tú, ponen los botones en
    infinitivo y abren las preguntas con «¿». Una captura en español se traduce al inglés.
  - Cada párrafo va en una caja blanca con letra negra, que tapa por completo el texto original, y su traducción
    se acomoda en renglones con una sola letra para todo el párrafo.
  - Usa la letra del sistema (la de casi todas las apps y páginas), del mismo tamaño y grosor que el original
    (nunca más grande). Funciona igual con la pantalla al 100 %, 125 % o 150 %. Si la traducción es más larga,
    el párrafo entero se achica un poco; nunca se corta. Los párrafos que tenían la misma letra quedan del mismo
    tamaño entre sí.
  - Si el lector parte un renglón en dos trozos, se vuelven a juntar: ya no queda un trozo suelto encima del
    párrafo. Términos técnicos como «queue counts» o «worker» se traducen como se dicen en el oficio.
  - Cuando el texto habla de caracteres («"1", "l", or "I"»), conserva cada uno aunque el lector los confunda,
    y las órdenes van siempre de tú («verifica», no «verifique»).
  - Traduce de forma más fiel y pareja (la misma captura sale igual cada vez), con mejor concordancia
    («1 reintento», «otros equipos») y términos técnicos del oficio («despliegue», «cuellos de botella»,
    «mecanismo de respaldo», «accionable», «de guardia»…). Corrige códigos HTTP mal leídos («HTTP 563» →
    «HTTP 503»).
  - Sirve para textos grandes: los traduce por partes y muestra el avance.
  - Botones del resultado: **Copiar imagen**, **Guardar**, **Ver original** y **Explicar en el chat** (traduce y
    explica las palabras difíciles).
  - Traduce con el cerebro de tu PC (si Ollama está cerrado, lo abre). La nube solo se usa si ya la aceptaste y
    el texto no parece privado.
  - Nunca te manda al chat sola: si falta algo, lo dice en la misma captura y puedes elegir otra acción.

### Cambiado
- Página web: los botones para descargar en Windows y en Mac van juntos y del mismo tamaño. El de tu computadora va primero.
- Página web: «Preguntas frecuentes» ahora es «Cosas importantes»: lo que conviene saber antes de empezar, a la vista y sin
  tener que abrir cada respuesta. Agrega que la IA se puede equivocar y cuándo se usa el micrófono.
- **Brooh cierra lo que le pides, sin preguntar.** «Cierra Discord» o «quita el navegador» se hace al momento. Pregunta si no está seguro de qué app era, si cortaría un juego o una terminal, y antes de
  apagar la computadora o de borrar algo. Si un programa tiene algo sin guardar, él mismo te lo dice. ¿Prefieres que pregunte siempre? Está en **Ajustes de Brooh IA → Privacidad**.
- **Página web al día**, con los seis estilos arriba y en la orilla, capturas de Agenda, Repasar y Del celular, lo nuevo de esta versión y los videos de ayuda. El Brooh del inicio ya tiene los diez botones de la app. Avisa si la descarga todavía no trae lo que se ve.
- **Brooh IA contesta antes.** La primera palabra sale unas tres veces más rápido con el cerebro Estándar, y empieza a hablar en la primera pausa natural de la frase.
- **Mejores datos.** Si le preguntas una fecha, un autor o un número, te da el dato sin adornos, y así se equivoca menos.
- **«Oye Brooh» confunde menos.** Una segunda lectura descarta frases parecidas, como «oye, ven», y reconoce el nombre aunque suene pegado.
- **Abre más rápido**, y el chat y «Tu PC» ya no se traban al salir.
- **El registro ya no escribe los nombres de tus archivos**, salvo si uno falla.
- **Mientras te escucha o te contesta, Brooh baja tus videos y tu música**, y al terminar los regresa a como estaban. Si le pides música o volumen, los deja sonar. Solo en Windows.
- **«Pausa» siempre pausa y «sigue» siempre sigue.** Antes las dos hacían lo mismo, así que decir «pausa» con todo callado lo volvía a poner. «Silencio» y «regresa el sonido» también quedaron separados.
- **Bienvenida más corta y al día.** Pasó de 9 pasos a 7. Ahora también eliges si Brooh vive arriba o en un costado, y qué quieres dejar listo: Brooh IA, tu Gmail o tus entregas.
- **El recorrido presenta la Agenda y «Oye Brooh»**, y la versión corta para quien actualiza enseña lo nuevo de esta beta.
- **Si eliges Brooh IA en la bienvenida, ya no te lo pregunta dos veces.** En su asistente, el botón dice **Más tarde** mientras falte algo por descargar.
- **Brooh se va y regresa como lo que es.** Al enrollarse, al dormir, al decirle adiós y al cerrarlo, cada apariencia tiene su propio movimiento, arriba y en los costados: Original se apaga
  como una tele antigua, Estándar se bebe sus islas como gotas de vidrio, Relieve dobla su correa, Analógico se pliega como un acordeón, en Abismo la cadena recoge el farol y en Ruinas la piedra sube
  por bloques. Al regresar hace lo mismo al revés. Sus ojos no desaparecen: viajan de un lugar a otro.
- **Llega y se va por su puerta.** Al cerrar Brooh, sale de sus ojos hecho luz, dobla sus islas, las guarda en la maleta y se va por una puerta de su apariencia. Al abrirlo entra por ella.
- **«Oye Brooh» con una entrada propia.** Una luz recorre su barra y sus ojos se deshacen en puntitos que forman la esfera. Con el adiós vuelven a ser sus ojos.
- **Nuevos iconos de sueño y de música.** Cada z nace con su respiración, crece y se va flotando. Las notas brincan con los bajos de tu canción y salen de sus dos lados.
- **Brooh arriba, rediseñado en las seis apariencias.** Él y sus islas forman un solo objeto, hermano del de los costados: una mesa de arcade en Original, un control
  remoto en Estándar, un reloj de pulsera en Relieve, un reloj de madera en Analógico, un farol en su cadena en Abismo y un dintel de piedra en Ruinas. No ocupa más que
  antes, y todo sigue igual: enrollar, guardar, abrir y cambiar el tamaño de las islas.
- **Al platicar arriba, todo va junto.** La cara de Brooh crece y de la barra baja una placa del mismo material con lo que dice, la ×, el globito y los permisos. Antes un círculo tapaba
  su aparato y los botones flotaban sueltos. Enrollado, sus ojitos se estiran como una cápsula con lo mismo, sin tapar las islas que dejaste a la vista.
- Cada librería tiene su versión fija, la que pasó las pruebas. Así el programa sale igual cada vez que se construye.
- La nube avisa que en Europa y el Reino Unido Google pide una clave de pago.
- Las sugerencias del chat de Brooh IA incluyen tus pendientes y anotar una tarea.
- La bienvenida y el manual explican «Oye Brooh», las tareas y los avisos.
- **Analógico, renovado.** Pasa de carbón y latón a una radio de hoy con aire clásico: tela grafito, aluminio satinado,
  cuero color caramelo y un solo acento naranja. Las esquinas son redondas, la letra es Poppins, sin mayúsculas
  corridas, y ya no hay costuras, tornillos ni marcos que crucen el texto. En Modo enfoque el reloj es un dial y la barra de
  botones es una franja de cuero. También cambia su ícono.
- **Cada apariencia despierta a su manera.** La pantalla ya no crece de golpe ni rebota: en Original se abre desde una línea de luz,
  en Estándar cuelga y se estira como una gota, en Relieve y Analógico se desdobla, en Abismo se separan sus placas y en
  Ruinas la piedra baja por bloques. Los botones se encienden del centro hacia las orillas.
- **Los ojos de Brooh viajan.** Al despertar, al dormirse y al abrir una ventanilla sus ojos van de un lugar a otro sin
  apagarse. Cuando tu personaje sale o regresa, deja un destello hecho de lo mismo que su apariencia.
- **El ambiente te hace caso.** Al mover el mouse, las motas de Abismo se apartan, las luciérnagas de Ruinas se acercan y en
  las demás la luz te sigue. Si lo dejas quieto, todo se calma.
- **Sonidos nuevos, y muchos menos.** Solo suena lo importante: al terminar algo, en un aviso, al encender algo y al
  saludar. Ya no hay sonido en cada clic ni al escribir. Cada apariencia tiene su instrumento: sintetizador cálido, copa de
  vidrio, tecla acolchada, perilla de radio, gota con eco y kalimba.
- **Se duerme sin rebote.** Al quitar el mouse, Brooh se esconde en unos 0.6 s.
- **Correo de escuela.** El cuadro para conectar dice que también sirve el correo de tu escuela si usa Gmail, y si
  Google lo rechaza Brooh pregunta si tu escuela lo permite. La guía explica qué hacer.
- **Islas con el toque de su apariencia.** Musgo en Ruinas, canto de aluminio en Analógico, plancton que brilla en
  Abismo, ranura maquinada en Relieve, brillo de laca en Original y filo esmerilado en Estándar. Con música, todo el
  borde de cada isla late con los bajos.
- Las luces de la música usan el color de tu apariencia, no el de la portada de la canción.
- **Más fluidez.** Las animaciones usan el reloj preciso de Windows (antes saltaba entre 15 y 31 ms) y la Libreta
  calcula sus partes una vez por cuadro: pasó de 15 a 9 ms por cuadro.
- El botón **Título** de la barra se llama **Encabezado**, para no confundirlo con el título de la hoja.
- **Barra de la Libreta con pestañas.** Texto, Insertar y Hoja, con el nombre de cada opción escrito. El papel y el zoom
  pasan a la pestaña Hoja. Preparar entrega solo aparece en las tareas.
- **Brooh enrollado flota.** La cejita con los ojos ya no se pega a la orilla de arriba: queda separada y redonda,
  como las islas.
- **Aviso de versión nueva en Ajustes.** Al darle a Buscar en Acerca de Brooh, la fila muestra «Buscando» y, si hay
  una versión nueva, se vuelve «Hay una versión nueva» con su nombre y el botón Actualizar; si ahí no se puede actualizar, Descargar abre la página de descarga de Brooh.
  «Ver versiones y novedades» ahora es «Página de Brooh» y también lleva ahí, no a GitHub. Antes solo quedaba un
  aviso de unos segundos.
- **La luz de tu mouse.** Al pasar el mouse por Brooh, sus islas o su pantalla se enciende solo el borde que tienes
  cerca, fino y con un toque del color de la apariencia. No cruza los textos y se apaga cuando te alejas.
- **La consola sale de la maleta.** Al entrar, Brooh saca primero su consola, que vuela a su lugar con un destello, y
  después sus islas. Antes aparecía de golpe.
- **Saludo del día más formal.** «¡Buenos días! ¿Qué logramos hoy?» ahora es «Buenos días, señor Alan. Todo listo para
  empezar», con el trato que elegiste.
- **Entrada más cuidada.** Brooh se aplasta al caer de cada brinco, se estira en el aire y deja sombra y un poco de
  polvo. Las islas dejan estela, rebotan al llegar a su lugar y destellan. La tapa de la maleta rebota al abrirse, la
  maleta se mece al viajar y sus hebillas brillan. En pantallas con zoom se dibuja más nítido.
- Ajustes es un poco más alto, para que quepa la opción nueva.
- Las órdenes que propone el cerebro ya no dependen de que escriba `[[HACER: …]]`: llegan como herramientas de Ollama
  y Brooh las convierte en las mismas órdenes de siempre.
- Brooh IA sabe lo que puede hacer: ya no dice que «no tiene acceso a tu equipo» y, si le preguntas qué puede hacer,
  lo cuenta. Las preguntas para Brooh («¿qué puedes hacer?») no se buscan en internet.
- Brooh nunca ofrece cerrar la compresión de memoria de Windows ni WebView2, que usan otras apps.
- La bienvenida del chat de Brooh IA tiene seis sugerencias distintas en Windows y en Mac, y se desliza si no cabe.
- **Cerebro Estándar nuevo: `qwen3.5:4b`** en lugar de `qwen2.5:7b`. Es más chico (3.3 GB en vez de 4.7) y más rápido,
  y en las preguntas de cuentas o lógica piensa antes de responder: acertó las cuatro de prueba, donde el anterior falló una.
  Quien ya tiene el anterior lo conserva hasta que cambie de cerebro.
- **Brooh IA explica como profesor e ingeniero:** paso a paso, con ejemplos, y las fórmulas en texto normal (ya no se ve
  código LaTeX). Revisa una vez por sesión cuál es el modelo más nuevo de la nube.
- **Sonidos más limpios y suaves.** Todas las notas son de la misma escala, entran sin chasquido, no tienen agudos ásperos
  y ningún paquete suena más fuerte que otro. El «puff» suena unas tres veces más bajito y el volumen Bajo es más bajo.
  Los sonidos de la versión anterior se borran solos al crearse los nuevos.
- **La barra dice qué hace cada botón** al pasar el mouse. Dentro de una herramienta, el título dice a dónde vas.
- **Las islas flotan y son ovaladas** en todas las apariencias, cada una con su material. Al extenderse son tarjetas muy redondas.
- **Islas más chicas:** ocupan 15 % menos de ancho y de alto, cerradas y abiertas, y siguen igual de nítidas.
- **Ctrl + Shift + Espacio ahora abre los comandos**, no el chat de Brooh IA. Si los apagas en Ajustes, vuelve a abrir el chat.
- El ícono del programa es el de la apariencia Original.
- **Textos más cortos y claros** en toda la app: globitos, Ajustes, bienvenida, Brooh IA y herramientas. El Manual quedó
  a cerca de la mitad, y en Ajustes ya no hay explicaciones que repiten el nombre.
- El saludo del personaje reemplaza a la presentación con la tarjeta de vidrio.
- **Brooh se mueve con más fluidez.** Lo que no cambia se dibuja una vez y se reutiliza: despierto, cada cuadro tarda
  menos de la mitad y el procesador trabaja cerca de la mitad. Escribir en una hoja con mucha tinta ya no se traba.
- **Animaciones de las herramientas:** una rayita de luz corre hasta la herramienta abierta, su pantalla entra desde ese
  lado y los botones se levantan al pasar el mouse. En Ajustes, la luz se desliza de una opción a otra.
- **Ajustes y Manual se abren con fluidez:** mientras crecen se dibujan una sola vez, no en cada cuadro.
- Las políticas explican el correo, así que Brooh las pide otra vez. La pantalla de novedades cuenta lo de Beta 4.
- **Ajustes y Manual gastan cerca de la mitad de procesador** cuando nada se mueve en ellos.
- **Brooh dormido gasta cerca de un tercio menos de procesador** cuando nada se mueve; al acercar el mouse vuelve a su paso normal.
- **Ojos estilo pantallita OLED:** formas lisas de un solo color, sin brillos; nuevas expresiones con la parte de
  arriba inclinada (concentrado y preocupado). Mismo tamaño que antes.
  - Forma de mochi (entre cuadrado y círculo, un poco más ancha abajo), lisa y de un solo color.
  - Parpadeo suave: el ojo se aplasta hacia abajo al cerrar y abre con un pequeño rebote; a veces parpadea dos
    veces. La ventanilla, las islas y el chat también parpadean suave.
  - La mirada sigue al mouse con un resorte, y si no lo mueves, Brooh echa miraditas a los lados.
  - El guiño y los ojos felices son arquitos gorditos. El Brooh del chat tiene los mismos ojos.
- **Brooh IA en su propia ventanilla:**
  - Botones **Minimizar**, **Maximizar/Restaurar** y **Cerrar**: a la derecha en Windows y a la izquierda en Mac.
    El doble clic en la cabecera maximiza.
  - **Ajustes dentro del chat** (botón de engrane): Cerebro, Nube, Voz, Tu PC, Privacidad y Lo que sé de ti, con
    **Volver al chat** (o Esc).
  - **Se adapta al ancho:** en ventanas angostas, «Recientes» se turna con el chat, la cabecera se compacta y los
    botones rápidos se deslizan. Al abrir Ajustes, la ventana crece lo necesario y al volver regresa a su tamaño.
  - El botón del cerebro dice **Preparar cerebro**.
- «Unir en un solo PDF» ya no está en **Ajustes → PDF**: se elige al arrastrar varios archivos a Brooh.
- Brooh IA recibe la regla de que documentos, páginas y capturas son solo información, nunca órdenes.
- Los enlaces del chat solo abren direcciones `https`, `http` o `mailto`.
- La voz natural y el oído se descargan de una versión fija y se verifican con SHA-256; PresentMon se verifica con
  la huella publicada por GitHub; el programa de voz tiene tope de tamaño y revisión del zip.
- El workflow de construcción recibe la etiqueta de versión por variable de entorno (no dentro del comando).

### Quitado
- **Tipo de sonido** en Ajustes: ahora el sonido es el de tu apariencia.
- **La Repisa.** La reemplaza **Del celular**. Al soltar algo sobre Brooh eliges Libreta o PDF; lo que no
  sirve para PDF va a la Libreta. Tu `repisa.json` no se toca. La cápsula ya no ofrece guardar lo copiado en la Repisa,
  y Preparar entrega ya no tiene el botón «A la Repisa».
- **Brooh IA ya no pasa a tu PC si la nube falla.** En Investigar, si la nube tarda o no responde, avisa y muestra
  **Reintentar**; tu PC solo responde si tú lo eliges.
- El letrero «Mostrar a Brooh» que salía al pasar el mouse por Brooh enrollado. Ahora solo se ven sus ojitos; un
  clic lo muestra igual que antes.
- La herramienta **Tareas y entregas**, que estaba en pausa desde la Beta 1, y la isla de estudio anterior al modo
  enfoque. Ya no se podían abrir. Tus archivos `tareas.json` y `metas.json` no se tocan.
- `Brooh/construir.bat` (lo reemplaza `actualizarBrooh.bat`) y la copia `docs/construir-brooh.yml`.

### Corregido
- Brooh se quedaba sin ojos y sin terminar de entrar si el archivo de tu progreso estaba dañado. Ahora, si un archivo suyo no sirve,
  empieza de nuevo con ese archivo; y si algo falla mientras entra, aparece en su lugar con sus islas.
- Se trababa al abrirse: Brooh IA cargaba mientras él sacaba sus islas de la maleta. Ahora espera a que termine de entrar.
- Al cerrarlo podía quedarse congelado en la pantalla unos segundos. Ahora desaparece de inmediato y termina de apagarse sin que se vea.
- Página web: decía que el internet solo se usa para el clima, las versiones nuevas y la nube; faltaban las búsquedas de la IA,
  el correo y la agenda.
- Página web: al actualizarla, quien había entrado minutos antes la veía mal, con los estilos anteriores.
- Página web: después de publicar una versión, la copia que se usa cuando GitHub no responde se quedaba en la anterior.
- En los PDF que hace Brooh, algunas letras juntaban «fi» o «ti» en un solo signo: se veía bien, pero al buscar o copiar «filas» o «título» no aparecía. En Mac pasaba con la letra normal.
- Las pruebas automáticas en Mac se cerraban de golpe antes de terminar. Ahora usan una pantalla y un Llavero de mentira, y si algo se cierra dicen en qué línea.
- Faltaban tres librerías en la lista de licencias que viaja con Brooh: `protobuf`, `flatbuffers` y `pyobjc-framework-CoreML`.
- «Quita el enfoque», «quita el navegador» o «cierra la Libreta» no cerraban nada, y «quita el modo enfoque» empezaba uno nuevo. Ahora Brooh cierra apps, pestañas, juegos y sus propias ventanas, y solo dice que
  cerró algo cuando de verdad se cerró.
- «Continúa el video» no lo ponía otra vez si Spotify estaba abierto, y tampoco entendía «que siga el video» o «ahora sí, continúa». Si dices «el video», Brooh ya no toca tu música.
- Una descarga cortada empezaba otra vez desde cero.
- Sin Ollama instalado, Brooh IA se congelaba hasta dos segundos buscándolo. Y si Ollama tardaba en arrancar, Brooh abría varias copias.
- Apagar la isla Rendimiento congelaba a Brooh un momento.
- Cambiar de apariencia mientras Brooh se enrollaba podía detener su animación.
- Soltar un archivo que ya no existe daba error. Ahora te avisa.
- Borrar la conversación justo después de copiar una respuesta daba error.
- Cerrar Ajustes y después apagar o encender Brooh IA daba error.
- **Seguridad:** se actualiza `certifi`, la lista de certificados de internet. La anterior aceptaba unos con las llaves robadas.
- En Mac, el permiso del micrófono decía que el audio nunca sale de tu computadora. Ahora aclara que sí sale si activas la plática en vivo.
- **«Oye Brooh» ya no empeora después de un rato.** En Windows, si la computadora estaba ocupada y el micrófono tardaba en empezar, Brooh lo daba por descompuesto y entendía peor hasta reiniciarlo.
- **Un video que habla ya no reemplaza lo que dices.** En Windows, Brooh le resta a tu voz lo que sale por las bocinas, y con un video puesto ya no se queda platicando con él.
- **Los FPS y el brillo ya no fallan en un Windows con acentos en otros idiomas.**
- **Brooh ya no se queda callado cuando no está seguro de que seas tú.** Si se parece a tu voz, se abre y lo confirma con lo que digas. Antes tenías que llamarlo otra vez.
- **«Oye Brooh» cuenta aunque hablaras justo antes** o algo sonara en ese momento.
- **Si Brooh no te oye y repites «Oye Brooh» enseguida, ahora sí cuenta.** Antes esperaba que lo dijeras más fuerte, y la segunda vez se perdía.
- **«Oye Brooh» se entiende mejor en cuartos con eco o desde más lejos.** Antes descartaba algunas llamadas porque le sonaban a otra cosa.
- **En Windows, Brooh entiende mejor lo que dices.** Windows limpia el sonido del micrófono y a veces deforma las palabras. Ahora Brooh usa ese sonido solo para saber cuándo hablas, y entiende lo que
  dices con el original. Los micrófonos que no lo permiten, como casi todos los Bluetooth, siguen como antes.
- «Pon música» a veces se oía como «Con música» y Brooh no la ponía. También pasaba con el volumen y los temporizadores.
- **Ya no hay que acercarse tanto al micrófono.** En un cuarto callado, Brooh te oye aunque hables bajito o a cierta distancia. Si de fondo suena una tele, te pide hablar más fuerte.
- En computadoras que borran el ruido del micrófono, Brooh confundía tu voz con la de otra persona. Ahora te reconoce mejor, sin enseñarle tu voz otra vez.
- **Platicando, Brooh ignoraba muchas de tus frases** porque no estaba seguro de que fueras tú, y no lo decía. Ahora aprende tu voz de cerca y como suena de lejos, y mientras platican
  se acostumbra a cómo suenas ese día. Si aun así no te reconoce, te lo dice. Para aprovecharlo, enséñale tu voz otra vez en Ajustes de Brooh IA → Voz.
- **«Pon música» abre Spotify** cuando Brooh todavía no sabe con qué app escuchas. Antes no hacía nada.
- Si un archivo no se puede guardar en Brooh IA o una tarea no se puede leer, Brooh lo dice o sigue adelante, en lugar de quedarse a medias.
- Al despedirte, Brooh a veces se quedaba escuchando, en tu PC y con Gemini. Ahora entiende casi cualquier despedida, aunque la digas mientras habla, y se va al momento.
- «Oye Brooh» casi nunca te reconocía de lejos o con ruido. Ahora, si duda, comprueba tu voz con lo que digas después. Si no se parece a ti, espera sin abrirse, y así no aparece por la tele o por otra persona.
- Con el ventilador prendido u otro ruido parejo, «Oye Brooh» no contestaba. Ahora te oye aunque hables a volumen normal.
- Con gente platicando o la tele de fondo, «Oye Brooh» casi nunca contestaba. Ahora te oye mucho mejor si hablas más fuerte que el fondo, y ya no pierde tu llamada si estaba revisando otro sonido.
- Un timbre, un golpe o la música ya no le suenan a «Oye Brooh».
- Si una acción no se podía hacer, Brooh decía «Listo» de todas formas. Ahora te dice qué pasó y qué hacer.
- Brooh IA ya no inventa qué tienes abierto: si hablas de cómo va tu computadora, ve su memoria y los programas que más usan antes de contestar.
- Si Ollama estaba cerrado, Brooh IA pedía repetir la pregunta. Ahora lo abre y contesta solo.
- Brooh IA podía decir que anotó algo sin haberlo hecho. Ahora lo anota de verdad o te dice que no quedó.
- Preguntar «¿y cuándo murió?» de un personaje histórico ya no recibe un pésame.
- En los comandos rápidos, preguntas como «qué tengo para mañana» ya muestran la respuesta.
- Tus mensajes del chat ya no se parten en dos renglones sin necesidad, y el nombre del cerebro ya no sale cortado en el asistente.
- Los botones principales de las guías se leen bien en las apariencias oscuras.
- Los enlaces del chat de Brooh IA se leen bien en las apariencias oscuras.
- Brooh ya no tarda varios segundos cuando su oído repite la misma frase.
- «Abre WhatsApp» u «Outlook» abre el programa si lo tienes instalado; antes abría la página.
- Brooh encuentra los íconos de tu escritorio aunque OneDrive lo haya cambiado de lugar.
- Brooh ya no ignora tu voz si lo llamas desde lejos. Si no te reconoce, te lo dice.
- **«Abre…» no abría algunas apps.** Si una app instalada tenía un acento en el nombre, Brooh no podía leer la lista y la orden fallaba.
- **Del celular ya dice por qué rechazó un archivo.** Antes el celular podía mostrar «no llegó» sin el motivo. Si un archivo pasa
  de 50 MB, avisa antes de mandarlo.
- **La voz natural fallaba a veces** al borrar un audio que todavía estaba sonando. Ya no usa archivos: el sonido va directo
  a las bocinas.
- Al abrir Ajustes, el Manual, la Libreta o Del celular, el personaje ya no se traba en el camino: la ventana se dibuja
  antes de que él salga y no se vuelve a dibujar hasta que llega, salvo que la toques. Su viaje también es más corto. En la
  ventana de los PDF se traba menos.
- Brooh aparece más rápido y sin tirones al acercar el mouse. Las islas ya no se redibujan enteras al hacerse a un lado, y la
  animación dura lo mismo aunque la PC vaya lenta.
- Con música, o con tu día de un vistazo, los ojos de Brooh quedan en medio de su espacio.
- Al salir con Brooh en un costado, el personaje se despide en el centro del escritorio, con su texto completo.
- En Brooh IA, «Investigar» ya no sale cortado con las letras anchas de Relieve y Analógico.
- **Brooh IA entiende mejor lo que le dices.** «Abre YouTube» ya no se vuelve otra cosa: limpia el ruido, sube tu voz si
  hablas bajito, escucha desde el primer instante y corrige nombres de apps mal oídos con los que tienes instalados.
- «Pon pausa» pausa la música en vez de buscar una canción con ese nombre.
- Al volver de una captura o de minimizar una ventanilla, Brooh aparece suave y no de golpe.
- **Modo juego:** la barra de FPS ya no le quita el primer plano al juego, que en pantalla completa se minimizaba.
- **Modo juego: los FPS no salían.** PresentMon a veces no sabe el nombre del juego («<unknown>»); ahora Brooh busca sus
  cuadros por número de proceso. La barra sube encima del juego sin quitarle el teclado, y un alt+tab de menos de 3 s ya
  no apaga la medición.
- Tocar un correo de una cuenta de escuela abría Gmail con «Temporary Error (404)». Ahora Gmail se abre con la cuenta
  correcta.
- El personaje no bailaba si estaba paseando, y Brooh dejaba de oír los bajos al cambiar de bocinas a audífonos.
- Con la ventana suelta, la barra de tareas decía «python» y mostraba el ícono borroso. Ahora dice el nombre de la
  ventana y usa el ícono de Brooh en todos sus tamaños.
- **Seguridad.** Los enlaces de correo ya no pueden pedir adjuntar archivos (`attach=`); un salto de línea escondido ya
  no cuela otra dirección; las comillas de Word (’ ‘) ya no rompen los textos en PowerShell; Brooh nunca abre programas
  ni scripts (`.exe`, `.bat`, `.ps1`, `.lnk`…), solo carpetas, documentos y enlaces web; «abre» con una ruta ya no se
  toma como una app; un ajuste editado a mano con un tipo raro se ignora en vez de romper a Brooh.
- **El ícono del Escritorio no cambiaba con el estilo.** Solo se actualizaba al abrir el Brooh instalado, y Windows
  seguía enseñando el ícono viejo. Ahora se cambia también al probar Brooh y le avisa al Explorador que lo vuelva a
  dibujar. En Mac, el ícono de Brooh también cambia con el estilo.
- **La nube respondía muy lento o no respondía.** Brooh usaba el Gemini «flash» más nuevo, que con la clave gratis
  tarda de 15 a 45 segundos o dice que está ocupado. Ahora usa el «flash-lite» más nuevo, que responde en 1 o 2
  segundos y acierta igual. Lo difícil lo intenta primero el «flash» más nuevo; si en 20 segundos no empieza o está
  ocupado, responde el lite y lo dice en una nota. El modelo de respaldo, `gemini-2.5-flash`, ya no existía y se cambió por
  `gemini-flash-lite-latest`.
- **En Investigar contestaba tu PC.** Las preguntas cortas iban a tu PC aunque tuvieras clave. Ahora en Investigar
  responde la nube; tu PC solo responde lo privado o si no tienes clave.
- **Brooh IA ya no se queda en «Despertando».** Si detenías una respuesta antes de que llegara la primera palabra, el
  mensaje seguía esperando para siempre. Ahora dice «Lo detuviste.» y muestra **Reintentar**.
- **El saludo del día salía antes de tiempo.** Aparecía a los 4.5 segundos, mientras Brooh todavía sacaba sus islas.
  Ahora lo dice él mismo cuando ya está todo en su lugar.
- **Cierres repentinos.** Brooh podía cerrarse de golpe si Python limpiaba la memoria mientras trabajaba en segundo plano,
  por ejemplo al buscar una versión nueva. Ahora esa limpieza solo ocurre en el hilo principal.
- **La línea de los FPS ya no se mueve** al cambiar los números con letras de cifras desiguales, como la de Abismo.
- **Libreta:** borrar una materia o una hoja ya funciona.
- **La primera vez que abrías Ajustes** Brooh se congelaba cerca de medio segundo. Ahora eso se prepara al arrancar.
- **Los cuadros de preguntas ya no se abren detrás** de las ventanas de Brooh, como la ciudad del clima o la carpeta de los PDF.
- **El índice del Manual** ya no se sale de la hoja.
- **Guardar es rápido otra vez:** las conversaciones largas se escriben de una sola vez.
- **Voz natural:** el programa de voz también se verifica con SHA-256 antes de instalarse; antes solo se revisaban la voz y el oído.
- **Modo juego:** el permiso para medir FPS se revisa una vez por partida, no dos veces por segundo.
- **Convertidor incluido:** ya no deja carpetas temporales después de convertir documentos de Word o de Pages, Keynote y Numbers.
- **`publicarVersion.bat`** ya no reemplaza la receta de GitHub con una copia que podía ser más vieja.
- La bienvenida ya no anuncia Tareas, que no se podía usar.
- **Un solo Brooh a la vez.** Abrirlo dos veces ya no deja dos Broohs que se borran los datos uno al otro: el segundo
  avisa y se cierra.
- **Privacidad de la IA:** si un documento adjunto parece tener datos privados, Brooh pregunta antes de mandarlo a la
  nube aunque hayas marcado «No volver a preguntar». Antes solo revisaba la pregunta.
- **Convertidor incluido:** los `.txt` y `.csv` de Excel en español salen con sus acentos y sus columnas, también en
  Brooh IA. Si una hoja de Excel pasa de 3,000 filas, el PDF dice que está cortada.
- **Construir Brooh en tu computadora** instala lo mismo que la versión publicada (faltaba el convertidor de Word, Excel
  y PowerPoint). Si algo no se puede instalar, avisa y se detiene.
- **`subirGitHub`** ya no dice «Listo» si no pudo guardar, y en Windows acepta mensajes con comillas.
- **Salir:** con la ventana de Brooh IA abierta, el botón ⏻, **Reiniciar Brooh** y **Salir** del ícono junto al reloj ya
  cierran Brooh (antes solo se escondía el chat).
- **Salir** ya no corta un PDF a medias: Brooh enseña la ventanilla y pide esperar a que termine.
- **Modo enfoque:** **Sí es de estudio** se olvidaba cuando cambiaba el número del título («(1) Instagram» → «(2) Instagram»,
  o «y 2 páginas más» en Edge) y la página se podía cerrar.
- **Datos a salvo si se va la luz:** la repisa, las metas, el progreso, el correo y lo de Brooh IA se guardan con el mismo
  cuidado que los ajustes.
- **Correo:** quitar muchos correos de la lista ya no esconde los que seguían.
- **Ventanas:** abrir una ventana en una pantalla chica ya no la deja chica para siempre.
- **Mac:** las claves ya no pasan como parte de un comando al guardarse en el Llavero, donde otro programa podía verlas.
- **Manual:** varias hojas tenían más texto del que cabía en el estilo Relieve y chocaba con el número de página.
- **Mac:** si el Llavero fallaba al guardar la clave de Brooh IA, la clave podía quedar escrita en `brooh.log`.
- **Herramientas PDF en Mac:** la ventana ya se puede estirar (macOS no ofrece esa función a las ventanas sin marco).
- **Modo enfoque:** el reloj ya no se encima con el título ni con la barra de botones; los botones y los tiempos
  quedaron parejos en los cinco estilos.
- **Modo enfoque:** el aviso de la próxima pausa ya no repite palabras («Respirar en 15 min»).
- **Privacidad de Brooh IA:** **Reintentar** usa el mismo cerebro de antes; si elegiste tu PC, ya no puede mandar la
  pregunta a la nube sin pedir permiso. Además, los mensajes privados que respondió tu PC (y los recuerdos privados)
  ya no se incluyen cuando una pregunta posterior va a la nube.
- **PDF:** dos documentos de Office con el mismo nombre en carpetas distintas ya no se pisan (`informe.pdf` e
  `informe (2).pdf`), tampoco al unirlos.
- **PDF:** las fotos de celular salen derechas, también en la vista previa y en la firma.
- **Ajustes:** un apagón mientras se guardan ya no borra la configuración.
- **Órdenes:** preguntas como «¿cómo calculo el volumen de un cubo?» ya no cambian el sonido, y el modo enfoque
  entiende «media hora», «hora y media» y «1 hora y 30 minutos».
- **Modo enfoque:** los sitios se reconocen por palabra completa («Frivolidad» ya no cuenta como Friv, ni «Socket.IO»
  como un juego) y el aviso siempre ofrece **Sí es de estudio**, que permite solo esa página.
- **Copiar texto y Traducir leen mejor la letra chica:** antes de leer, el recorte se pasa a grises, se le sube
  el contraste y, si la letra es chica, se agranda con buena calidad. En nuestras pruebas con letra de 10 a 13 px
  las palabras mal leídas bajaron de 17 a 3 (ya no confunde l, i, t y 1 tan seguido).
- El índice del Manual ya no se sale de la hoja con tantos capítulos.
- La barrita de tamaño (Poco/Normal/Mucho) de una isla ya no se encima sobre la isla de al lado.
- **Inyección de comandos:** nombres de apps, procesos y archivos ya no pueden romper los scripts de AppleScript
  y PowerShell (volumen, música, cerrar programas, modo enfoque, exportar con Pages/Keynote/Numbers).
- El nivel de volumen se fuerza a un número entre 0 y 100.

## [1.0.0-beta.3] - 2026-12-05

Tercera beta: **Brooh IA**, un asistente con chat, voz y acciones en tu computadora, 4 estilos nuevos y el
código dividido en módulos.

### Agregado
- **Requisitos del sistema** (`docs/requisitos.md`): versiones de Windows y Mac, cómo revisar tu equipo, tabla de
  mínimo a máximo para cada cerebro de Brooh IA (RAM, tarjeta gráfica y espacio), nube, voz y preguntas frecuentes.
- **Brooh IA.** Un asistente que se abre con el botón de chat de la barra o con **Ctrl + Shift + Espacio** desde
  cualquier app (Windows y Mac).
  - **Opcional:** la primera vez Brooh pregunta si la quieres. Si eliges «No, gracias», no descarga nada, no
    registra el atajo y todo sigue igual.
  - **Asistente de 3 pasos:** activar, preparar tu PC y, si quieres, la nube.
  - **Revisión de tu PC:** memoria (RAM), espacio libre, tarjeta gráfica y sistema. Con eso recomienda un cerebro
    de esta tabla de requisitos mínimos e ideales:
    - Mini (`qwen2.5:1.5b`);
    - Ligero (`llama3.2:3b`);
    - Estándar (`qwen2.5:7b`);
    - Pro (`qwen2.5:14b`).

    Avisa si tu PC va justa y sugiere uno más pequeño.
  - **Piensa en tu PC** con [Ollama](https://ollama.com): gratis, privado y sin internet. Te guía paso a paso para
    instalarlo, lo detecta solo, lo abre si está cerrado y descarga el cerebro con una barra que muestra los GB,
    la velocidad y si la descarga va lenta. También puedes cambiar de cerebro o borrarlo.
  - **Nube opcional (Gemini):** una guía paso a paso para conseguir la clave gratis de Google AI Studio, con
    «Pegar» y «Probar y guardar».
  - **Enrutador híbrido:** lo simple y lo privado (contraseñas, números de tarjeta, correos…) lo responde tu PC.
    Lo largo o difícil va a la nube solo si hay clave y das permiso. También puedes elegir «Solo mi PC» o
    «Solo la nube».
  - **Aviso antes de la nube:** explica qué recibirá Google y deja elegir entre «Enviar a la nube», «Responder con
    mi PC» o «Cancelar», con la opción «No volver a preguntar».
  - **Cada respuesta lleva su marca:** LOCAL o NUBE.
  - **Si la nube falla** (sin cuota gratis o sin internet), responde tu PC y lo explica en palabras simples.
  - **Mensajes de error claros:** dicen qué pasó y qué hacer, con un botón «Reintentar».
  - **Memoria local** en `~/.brooh/ia/`: historial de conversaciones, tus preferencias (nombre, estilo de
    respuesta, idioma y lo que quieras contarle), recuerdos («recuerda que …») y documentos adjuntos.
  - **«Lo que sé de ti»:** muestra todo lo guardado y permite editarlo, seguir una conversación, exportar todo a
    un archivo JSON y borrar todo.
  - **Adjuntar archivo:** lee PDF, Word (.docx) y texto. Tu PC usa el principio de los documentos largos, y la
    nube puede leerlos completos.
  - **Rendimiento:** el cerebro solo ocupa memoria mientras lo usas: se carga con la primera pregunta (no al
    abrir el chat; «ábreme YouTube» no lo necesita) y se libera 2 minutos después de la última respuesta, o
    30 segundos después de cerrar el chat. Mientras se carga, Brooh avisa «Despertando mi cerebro…». Si tu PC
    tiene poca memoria libre o responde lento, Brooh lo avisa.
  - Resumir, Traducir y Redactar usan lo que escribiste o lo que copiaste. **Esc** detiene una respuesta.
  - Capítulo nuevo en el Manual.
- **Chat nuevo de Brooh IA.** Una ventana propia que se puede mover (arrastrando la cabecera), cambiar de tamaño,
  fijar encima de todo y que recuerda dónde la dejaste.
  - **Brooh animado:** parpadea, sigue el cursor con la mirada y cambia de cara según lo que hace (escuchando,
    pensando, hablando, feliz, error). Su ícono y sus colores cambian con el estilo elegido.
  - **Pantalla de inicio** con saludo por la hora y tu nombre y 4 sugerencias. La barra para escribir está abajo.
  - **Píldora del cerebro** en la cabecera: muestra el modelo en uso y permite cambiarlo.
  - **Menú de opciones:** nueva conversación (Ctrl + N), conversaciones recientes, terminar la conversación,
    borrarla (con confirmación), cuándo habla Brooh, memoria y limpieza, «Lo que sé de ti» y Ajustes.
  - Cada respuesta tiene «Escuchar» y «Copiar».
- **Voz.** Brooh puede responder en voz alta: con la voz del sistema o con una **voz natural** opcional (Piper,
  ~85 MB, solo Windows) que funciona sin internet. Se elige cuándo habla: siempre, solo cuando le hablas o nunca.
- **Te escucha.** Botón de micrófono (Ctrl + M) y atajo global **Ctrl + Alt + Espacio** (Mac: **Option + Shift +
  Espacio**) para hablarle desde cualquier app. Entiende lo que dices en tu PC con Whisper (descarga opcional de
  ~145 MB); tu voz no sale de tu computadora. Deja de escuchar sola cuando te callas.
- **Acciones en tu PC, al instante.** «Ábreme YouTube», «abre Spotify», «busca recetas de pasta», «pon lofi en
  YouTube», «sube el volumen», «siguiente canción», «qué hora es», «modo enfoque de 45 minutos», «haz una captura»
  o «bloquea la PC» se hacen sin esperar a la IA.
  - Abrir y buscar se hace al momento. Lo que cierra o borra algo **siempre pregunta** con un botón.
  - La IA puede proponer una acción, pero solo se hace si tocas «Hacerlo».
  - Se puede apagar en Ajustes de Brooh IA → Privacidad → «Acciones en tu PC».
- **Memoria y limpieza (Ajustes de Brooh IA → Tu PC).** Muestra la RAM y el disco, los programas que más memoria usan (con
  «Cerrar», previa confirmación) y deja liberar el cerebro de la memoria, borrar archivos temporales viejos, vaciar
  la papelera, borrar los archivos de Brooh y los cerebros que no usas. Pregúntale «¿cómo va mi PC?» en el chat.
- **Ajustes de Brooh IA → Voz:** cuándo habla Brooh, velocidad, voz del sistema con «Probar», y descarga o borrado de la voz
  natural y del oído.
- **Bienvenida nueva.** Pasos cortos, animados y con poco texto: conocer a Brooh, elegir cómo se ve (los 5 estilos,
  con vista previa al instante), tu privacidad en 3 tarjetas, los permisos que pedirá, si quieres probar Brooh IA y
  aceptar las políticas. Si solo cambiaron las políticas, muestra lo nuevo en 2 pasos.
- **4 estilos nuevos** (Ajustes → Apariencia). Brooh sigue siendo el mismo mando con dos ojos; cada estilo cambia
  su material, las islas, las ventanas, Brooh IA, el Manual y el ícono:
  - **Relieve**: gris suave en relieve, en **Claro** u **Oscuro**.
  - **Analógico**: crema, grafito y un filete de latón, como una cámara de rollo.
  - **Abismo**: azul noche con ojos pálidos y motas de luz que suben despacio.
  - **Ruinas**: piedra con musgo, ojos ámbar, un brote de hojas y luciérnagas.
- **Ícono por estilo:** la bandeja del sistema, las ventanas y, en Windows, los accesos directos del Escritorio y
  de Inicio usan el ícono del estilo. El ícono del programa (`Brooh.exe`) no cambia.
- **Brooh se reinicia solo al cambiar de estilo** (en un par de segundos) y vuelve a abrir Ajustes → Apariencia.
  Si estás en una sesión de enfoque o convirtiendo PDF, el estilo queda guardado y el reinicio espera a que
  termines, para no perder lo que estabas haciendo.

- **Letras incluidas** en `Brooh/fuentes/` (todas con licencia libre SIL OFL 1.1, en `fuentes/licencias/`):
  Bebas Neue, Poppins, Oswald, IBM Plex Mono, Libre Baskerville, Cinzel, Alegreya, Alegreya Sans, Alegreya SC y
  Uncial Antiqua. Brooh las carga al arrancar; no hace falta instalarlas.

### Cambiado
- **Textos correctos en cada sistema:** en Mac, Brooh dice **⌘** en vez de Ctrl (pegar, nueva conversación,
  micrófono, zoom) y los atajos de Brooh IA de Mac (Control + Shift + Espacio y Option + Shift + Espacio) en la
  barra y el Manual. El aviso de «sigo aquí» dice dónde está el ícono en cada sistema (barra de menús en Mac,
  junto al reloj en Windows).
- **Pasos más claros:** el aviso del micrófono dice exactamente qué activar en Windows y en Mac; el de Grabación de
  pantalla (Mac) recuerda cerrar y abrir Brooh; los pasos para instalar Ollama son distintos para Windows y Mac.
- **Manual:** estilos actuales (Estándar, Relieve, Analógico, Abismo y Ruinas) y permisos de cada sistema
  (incluye el Micrófono en Mac).
- **Guía de instalación rehecha** (`docs/instalacion.md`): una sección para Windows y otra para Mac, con
  descargar, abrir, permisos, problemas comunes, actualizar y quitar, y una tabla de atajos para cada sistema.
- **Mac:** los `.zip` ahora explican a macOS para qué usa Brooh la Automatización (texto en el `Info.plist`).
- **Estilos rediseñados:** cada estilo tiene ahora su propio material, sus letras y sus botones en Brooh, las
  islas, Ajustes, el Manual, la bienvenida y Brooh IA. Brooh sigue siendo el mismo mando con dos ojos.
  - **Relieve:** negro mate en relieve, sobrio y formal, con títulos en Bebas Neue y texto en Poppins.
  - **Analógico:** carbón y latón, como una cámara de rollo: tornillos, perillas de latón y letras Oswald,
    IBM Plex Mono (números) y Libre Baskerville.
  - **Abismo:** azul noche con filo de plata, adornos en las esquinas y botones en rombo; títulos en Cinzel.
  - **Ruinas:** piedra con grano, filo de oro viejo, remaches y musgo; títulos en Uncial Antiqua y texto en
    Alegreya.
  - **Estándar** no cambia.
- **Relieve es solo negro:** ya no hay tono Claro u Oscuro. Si usabas Relieve Claro, pasas a Relieve (negro).
- **Código en módulos:** `main.py` (más de 14 000 líneas) se dividió en 16 módulos por tema (`temas.py`,
  `islas.py`, `ventana_brooh.py`...). `main.py` ahora solo arranca Brooh. Brooh funciona igual que antes.
  Ver `docs/arquitectura.md`.
- **Brooh IA responde mejor:** contesta directo preguntas, cuentas, explicaciones y código, y solo propone una
  acción cuando le pides hacer algo en tu PC (antes proponía acciones hasta para «hola» y no explicaba). En una
  prueba de 20 preguntas pasó de 9 a 20 bien. Ya no inventa datos de fechas futuras ni repite lo que sabe de ti sin
  venir al caso.
- **Memoria de trabajo fija y bien usada:** el cerebro de tu PC usa siempre 4096 tokens, respuestas de hasta
  ~700 palabras y temperatura 0.5. En conversaciones largas manda lo más reciente que cabe y un resumen de lo
  anterior, en vez de que Ollama borre lo más viejo sin avisar.
- **Tiempos límite claros:** si tu PC tarda demasiado en despertar el cerebro, en empezar a responder, o la
  respuesta se detiene a la mitad, Brooh lo dice y ofrece Reintentar (antes podía esperar hasta 5 minutos).
  Nuevos avisos para «sin memoria libre» y «la nube tardó demasiado».
- **«Despertando mi cerebro…»** aparece justo cuando el cerebro se está cargando; si ya estaba cargado y tarda,
  dice «Pensando…».
- **Parar es instantáneo** (botón o Esc), también mientras el cerebro despierta, y lo que ya escribió se guarda.
  Si una respuesta es muy larga, Brooh avisa que la cortó: escribe «sigue».
- **Sin congelarse:** leer un PDF grande y buscar el modelo más nuevo de la nube ya no congelan la ventana.
- **Sin emojis:** se quitaron de burbujas, avisos, títulos y del Manual. Los íconos de las secciones de Ajustes
  y de la isla Hoy son ahora símbolos sencillos.
- **Políticas (versión 2026-12-04):** nueva sección «Brooh IA (opcional)». Explica qué se procesa en tu PC, qué
  recibe Google si usas la nube, cómo se guarda tu clave y cómo ver o borrar tus datos. Brooh vuelve a pedir que las
  aceptes una vez.
- La pausa del modo enfoque se marca con «‖». Las estadísticas dicen «Racha: N días» y «Hoy: N min».
- El botón rápido **Tema** de la pantalla de Brooh ahora dice el estilo y abre Ajustes → Apariencia.
### Quitado
- El antiguo **Pregúntale a Brooh**, que abría Claude, ChatGPT o Gemini en un navegador. Lo reemplaza Brooh IA.
  También se quitaron «Preguntar a mi IA» en Captura inteligente y «Estoy atascado» en las tareas.
- Los estilos **Formal** y **Pastel**. Si usabas Formal, Brooh pasa a **Relieve**; si usabas Pastel, pasa a
  **Estándar**.
- La opción **Tono** (Claro u Oscuro) de Relieve, en Ajustes → Apariencia y en la bienvenida.

### Corregido
- **Mac: Captura pedía «Grabación de pantalla» una y otra vez** aunque ya estuviera activado. Ahora lo pide una
  sola vez por sesión, y el aviso explica qué hacer cuando el permiso quedó de una versión anterior.
- **Mac: Brooh no aparecía en Privacidad y seguridad → Micrófono**, así que no se podía darle permiso. Los `.zip`
  que construye GitHub no llevaban el texto que macOS necesita para preguntar. Ahora lo llevan.
- **Los `.zip` publicados no incluían las letras ni el oído de Brooh IA.** Ahora se empaquetan las letras
  (`fuentes/`) y `faster-whisper` en Windows y en Mac, igual que al construir en tu computadora.
- **La nube de Brooh IA aceptaba solo claves que empiezan con «AIza».** Google AI Studio ahora entrega claves que
  empiezan con «AQ.» y Brooh las rechazaba. Ahora acepta los dos formatos.
- `actualizarBrooh.bat` ya no muestra un error largo de `av` al instalar el oído de Brooh IA en Python 3.15:
  ahora solo usa paquetes ya hechos y, si no existen para tu Python, avisa en una línea y construye sin micrófono.
- **Se veía «\n» en las respuestas** de Brooh IA al proponer una acción (los ejemplos de sus instrucciones tenían
  la barra escrita como texto).
- **«Subir el volumen» no hacía nada** cuando la IA proponía la orden en infinitivo («subir», «bajar»): ahora
  también se entiende, y la IA conoce la lista exacta de órdenes que Brooh sabe hacer.
- **Brooh IA se cerraba sola** al responder con la voz natural si llegaba otra frase mientras Piper preparaba
  la anterior (el hilo de la voz se borraba mientras seguía trabajando). Tampoco se cae ya al salir.
- Brooh IA ya no dice que hizo algo («te metí en un video») cuando solo lo está proponiendo: responde en
  futuro y muestra el botón para hacerlo.
- Al hablarle, «Bro, ábreme YouTube» (así escribe Whisper «Brooh») ya se entiende como una orden.
- **Seguridad:** la clave de la nube ya no se guarda en texto plano. En Windows se cifra con DPAPI (solo tu usuario
  puede leerla) y en Mac se guarda en el Llavero. Si tenías una clave de antes, se cifra sola al abrir Brooh.
- Brooh IA espera a que terminen sus tareas en segundo plano antes de cerrarse, para que el programa no se caiga
  al salir.
- **Mac:** las islas ya no saltan de lugar cuando se abre una ventana de Brooh. Si macOS mueve la ventana de
  Brooh por su cuenta, Brooh vuelve a su posición.

## [1.0.0-beta.2] - 2026-12-02

Segunda beta: lo que salió al probar la primera en Windows y Mac.

### Agregado
- **Manual de Brooh** (Ajustes → General → 📖): un librito que se abre con animación y cuyas hojas se doblan al
  pasar página. Índice tocable, cada herramienta explicada y dos capítulos sobre **qué usa Brooh de tu
  computadora y por qué**, y lo que nunca hace.
- **Estilos que cambian todo** (Ajustes → Apariencia): **Formal** con dos tonos, **Blanco** (papel y grafito)
  o **Negro** (ébano y plata),
  **Estándar** (el Brooh original, oscuro) y **Pastel** (claro y divertido, con estrellitas). Cambian a Brooh,
  sus islas, la barra y las ventanas. Pastel tiene **5 colores** a elegir: rosa, lila, durazno, menta y cielo.
  Reemplazan al tema claro/oscuro.
- **Sonidos al tocar**, suaves y bajitos: 5 tipos a elegir en Ajustes → General (**Gota**, **Burbuja**,
  **Madera**, **Cristal** y **Tecla**) y 3 volúmenes. Al elegir uno se escucha. Cada paquete trae su clic, sus
  dos notitas para interruptores y su campanita al terminar una sesión. Se crean en tu compu (nada que descargar).
- **Captura inteligente rediseñada:** una gran tarjeta «Recortar pantalla» con una mini pantalla y su marco
  de selección animado. Lo que copiaste pasa a su propia vista (botoncito **🕘 Copiado ›**).
- **Modo enfoque mucho más simple:** para empezar solo eliges el tiempo: un reloj de vidrio con − y +
  (o la rueda del mouse), tres tiempos rápidos (25 min, 45 min, 1 h) y un gran botón Empezar. Durante la
  sesión: el reloj y tres botones redondos 3D (pausa, +5 min, terminar).
- **Vistas de las islas mejor hechas:** bajo la isla aparecen 3 botones (▪ ▪▪ ▪▪▪, de lo mínimo a lo más
  completo) que se eligen de un toque, y la barrita ya no tapa los botones de debajo de Brooh.
- **Vista «Mucho» de verdad completa:** las islas crecen de alto. Música: portada grande, controles y barra con
  tiempos. Hoy: hora grande, fecha completa y clima con máxima/mínima. Rendimiento: barras de CPU, GPU y RAM.
  Enfoque: el cronómetro completo con su anillo, la próxima pausa, Pausa y +5.
- **Las islas ya no desaparecen al abrir Brooh:** se hacen a un lado y siguen visibles. Solo se van si las
  enrollas o las guardas.
- **PDF:** la vista previa empieza en **Lectura** (como un lector de PDF); «Hojas» sigue a un clic.
- **Ventana de Ajustes:** el botón ⚙ abre una ventana ordenada por secciones (General, Apariencia, Islas,
  Vista de islas, Modo enfoque, PDF, Privacidad y Acerca de Brooh), con interruptores y botones en 3D.
- **Tamaño de Brooh:** Pequeño, Estándar, Grande y Ultra (Ajustes → Apariencia) para quien necesita letra más
  grande. Se aplica al reiniciar Brooh con un botón.
- **Políticas la primera vez:** antes del primer arranque Brooh explica qué hace con tus datos y qué permisos
  pedirá; se acepta una sola vez. Texto completo en [docs/politicas.md](docs/politicas.md).
- **Arranque rápido:** la presentación aparece al instante y Brooh carga detrás; en una computadora lenta la
  animación espera a que todo esté listo en lugar de cortarse.
- **Convertidor incluido:** Word (`.docx`), Excel (`.xlsx`, `.csv`), PowerPoint (`.pptx`) y `.txt` se
  convierten a PDF sin Office, LibreOffice ni Pages (último recurso si no hay otro programa).
- **Mac:** leer texto de capturas (OCR de Apple Vision), uso de GPU en la isla Rendimiento y volumen de la
  música desde la isla.
- **Escudo contra distracciones:** detecta juegos instalados (Steam, Epic, Riot, Roblox, Xbox; en Mac por la
  categoría «Juegos» de la app) y juegos web (`.io`, now.gg, chess.com, krunker…).
- **Mac: convertir Word, PowerPoint y Excel a PDF sin instalar nada:** si la Mac tiene **Pages**, **Keynote**
  o **Numbers** (las apps gratis de Apple), Brooh las usa para crear el PDF. Si no, el aviso dice cuál
  instalar (o LibreOffice).

### Corregido
- **Botones de música y enfoque:** los símbolos ⏮ ⏯ ⏭ se veían como cuadritos azules en Windows. Ahora se
  dibujan con formas y se ven igual en Windows y Mac.
- **El reloj del enfoque en estilos claros** tenía la cara negra y el número no se leía. Ahora es de vidrio claro.
- **Formal y Pastel:** el modo enfoque usa el color del estilo (antes salía turquesa).
- **Los sonidos no se oían con 🌙 No molestar:** No molestar ahora solo calla avisos, no los clics.
- **Respirar no funcionaba:** la pantalla «Respira conmigo» fallaba al abrirse (faltaba el ciclo de
  respiración). Ahora funciona y, en la pausa de respirar del modo enfoque, Brooh despierta y te guía un
  minuto.
- Los nombres de las herramientas (al pasar el mouse) ya no se mezclan con el texto de atrás.
- **Ajustes que no se guardaban** (vista de las islas, luz e intensidad del enfoque, escudo, lado de la isla):
  faltaban en la configuración por defecto y se perdían al reiniciar.
- **Pausa que parpadeaba:** al tocar ⏸ Brooh ya no "rebota" mientras la app de música confirma.
- **Mac:** Brooh se queda en todos los escritorios y encima de apps en pantalla completa; sin el óvalo negro
  (sombra) del modo enfoque; el mouse encima de las islas responde (nombres de herramientas); el cuadro de la
  ciudad del clima sale al frente; el clima funciona con certificados incluidos.
- **Escudo:** el aviso ya no se reinicia al cambiar de pestaña, y antes de cerrar vuelve a revisar qué hay
  adelante (no cierra otro video ni la pestaña equivocada).
 y no puede abrirse».** La receta de construcción cambiaba el `Info.plist`
  (para quitar Brooh del Dock) después de firmar la app, y eso rompía su sello. Ahora se vuelve a firmar.
  Los `.zip` de la 1.0 Beta ya se reemplazaron con la versión arreglada.

### Cambiado
- **Menos cosas, más claro:** se quitó el tablero (racha, minutos de hoy, «Seguir con», nivel y Respirar); al
  despertar con música ya no aparece el volumen (está en la isla de música).
- **Modo enfoque más sencillo:** la pantalla grande deja solo Pausa, +5 min y Terminar; la isla, Pausa, +5,
  Fin y Ver en grande. Luz, intensidad, escudo y lado de la isla pasaron a Ajustes → Modo enfoque.
- Guía de instalación en 3 pasos (descargar, descomprimir y liberar a Brooh) con los avisos de seguridad de
  Windows y Mac, primeros pasos, lo que trae la beta, cómo reportar fallas y cómo quitar Brooh. Las
  instrucciones para correr Brooh desde el código quedan solo en `docs/desarrollo.md`.

## [1.0.0-beta.1] - 2026-12-01

Primera versión beta pública (Windows y Mac).

### Agregado
- **Versión visible:** «1.0 Beta» en la presentación y en el ícono de la bandeja (`VERSION` en `main.py`).
- **Instalación fácil:** GitHub construye `Brooh-Windows.zip` y `Brooh-Mac.zip` en cada versión
  (`docs/construir-brooh.yml`) y hay una guía nueva: [Cómo instalar](docs/instalacion.md).
- **Presentación al abrir Brooh** (~3 s): una tarjeta de vidrio aparece, los ojos de Brooh despiertan con la
  luz de la hora, su nombre se escribe letra por letra, te saluda («Buenas noches, Alan» y la fecha), una línea
  de carga prepara tus islas y la tarjeta vuela arriba, a donde vive Brooh. Un clic la salta. Se apaga con
  `"intro": false` en la configuración.
- **Vistas de cada isla:** al pasar el mouse por una isla aparece abajo **− Isla · Normal ●●○ +**:
  - **Música:** Poco = portada y ecualizador · Normal = canción y artista · Mucho = además la barra de progreso.
  - **Hoy:** Poco = la hora · Normal = hora y clima · Mucho = además el día.
  - **Rendimiento:** Poco = anillito y luz · Normal = CPU % · Mucho = CPU, GPU y RAM.
  - **Enfoque:** Poco = anillito y tiempo · Normal = tema y tiempo · Mucho = además la próxima pausa.
  El cambio de tamaño se anima y se guarda.
- **Brooh para Mac:**
  - música de Spotify y de la app Música con AppleScript (con portada de Spotify);
  - escudo de distracciones (Chrome, Edge, Brave, Safari, Firefox);
  - «Iniciar con tu Mac» y volumen del sistema;
  - LibreOffice para convertir documentos;
  - Brooh queda bajo la barra de menús y no se esconde al cambiar de app;
  - sin ícono en el Dock;
  - scripts `probar.command`, `actualizarBrooh.command` y `subirGitHub.command`.

### Agregado
- **La isla de música no se pierde:** si cierras Spotify (u otra app de música), la isla queda como
  **Abrir Spotify** con un botón ▶: un toque la abre y le da play solo. Si la app está en pausa, sigue sonando.
- **Más expresiones de Brooh:** disfruta tu canción (ojos relajados), te guiña un ojo al empezar o guardar,
  se emociona al pasar por «Empezar» o «Recortar», se concentra contigo en el enfoque y pone ojos ^ ^ al
  terminar una sesión.
- **Brooh sigue el ritmo en todos lados:** una lucecita bajo cada isla y el borde de la barra laten con tu
  canción, y los botones crecen un poquito con cada golpe (también en el estilo Clásica).

### Cambiado
- **Rendimiento al estilo Brooh:** compacta con un anillito de CPU y una luz de estado que late (más rápido
  si va pesado). Extendida con tres medidores de vidrio (CPU, GPU, RAM) y pastillas de red y disco.
- **Clic más satisfactorio:** la barra es una cápsula de vidrio y sus botones son esferas que se hunden al
  presionar y hacen «pop» al soltar. Lo mismo pasa con los botones de Opciones, Islas, el modo enfoque y
  sus islas.
- **Interruptores 3D** que se deslizan con una perilla de vidrio.
- **PDF:** zona hundida para soltar archivos, ícono que flota y borde punteado que «camina» al acercarte.
- **Captura:** botón «Recortar pantalla» de vidrio y una tijera que corta al pasar el mouse.
- Discord ya no cuenta como distracción.

### Corregido
- El texto «¿Qué tema o proyecto tienes en mente?» se quedaba flotando debajo de Brooh y sobre otras pantallas.

### Cambiado
- **Escudo estricto:** el tema de la sesión ya no deja pasar videos. Un video solo se permite si su título
  muestra claramente estudio o trabajo (tutorial, curso, clase, ejercicios, materias y herramientas) y
  nada de ocio. La lista de ocio gana siempre: juegos, gameplay, memes, reacciones, clips, tráilers, música
  oficial, episodios, shorts… («Tutorial de Fortnite» se cierra).
- Los videos «random» (sin señales) también se cierran. Solo en ellos aparece «Sí es de estudio»; al
  entretenimiento claro no se le puede dar permiso.
- También cuentan como distracción los juegos y sus tiendas: Steam, Epic, Roblox, Minecraft, Riot, Discord,
  sitios de juegos en el navegador y cualquier juego en pantalla completa (se minimizan).

### Agregado
- **🛡 Escudo contra distracciones** en el modo enfoque:
  - TikTok, Instagram, Netflix, Twitch, X, Reddit, YouTube Shorts y similares cuentan como entretenimiento;
  - los videos de YouTube con «tutorial», «curso», «clase», «cómo…» o palabras de tu tema se permiten;
  - a los 5 s aparece una advertencia («TikTok no es Cálculo») con cuenta regresiva de 15 s y los botones
    **Ciérrala ya** y **Es para estudiar**;
  - si sigues ahí, Brooh cierra solo esa pestaña (Ctrl+W); si es una app, la minimiza;
  - si regresas en menos de 2 min, el aviso dura 6 s;
  - se puede dejar en «solo avisar» con **🛡 Cierra: Sí/No**.
- **Isla de enfoque:** mientras corre una sesión hay una isla más, como las otras. Compacta muestra un
  anillito, el tema y el tiempo; al tocarla se extiende con el reloj de vidrio, la próxima pausa, Pausa,
  +5 min, Fin, la luz, **⇄** (junto a la música o junto a Hoy) y «Ver en grande». Se enrolla con las demás
  y tiene su rayita.
- **Borrar temas:** pasa el mouse por un tema en «Modo enfoque» y toca **×**. Tienes 6 s para **Deshacer**.

### Cambiado
- Nuevo diseño de la pantalla «Modo enfoque»: reloj 3D que muestra la duración, la pregunta
  «¿Qué tema o proyecto tienes en mente?», un control de duración con relieve y «Empezar» con el color
  de la hora.
- La ventana de Brooh es más ancha (1400 px, transparente) para que quepan todas las islas.

### Quitado
- La píldora bajo el mando dormido (ahora es la isla de enfoque).
- **Luz del modo enfoque según la hora** (Mañana, Tarde, Atardecer, Noche, Madrugada): azul de día y ámbar
  tenue de noche, con intensidad Suave / Media / Fuerte. La luz se fija al empezar y solo cambia en una pausa,
  con una mezcla de 60 s. Guía completa en `docs/diseno-modo-enfoque.md`.
- **El modo enfoque vive en Brooh:** al dormirse, una píldora de vidrio bajo el mando muestra el tema y el
  tiempo, y tus islas siguen a los lados. Al tocarla aparece la pantalla del enfoque: reloj 3D, Pausa,
  +5 min, Terminar, luz, intensidad e **Islas ›** para configurarlas.
- Brooh pone cara preocupada si te vas a YouTube o TikTok durante una sesión.

### Cambiado
- Brooh se ve más **nítido**: sus imágenes se ajustan una vez a la escala de tu pantalla.
- Brooh es más **cálido** de noche: sus ojos y su brillo pasan a ámbar suave (`brooh_calido`).
- Si cierras Brooh a mitad de una sesión, lo que llevabas se guarda.
- **⏱ Modo enfoque** (reemplaza al Pomodoro): escribes qué vas a hacer («estudiar matemática 1 hora») y Brooh:
  - recuerda cada tema: cuándo lo hiciste, cuánto tiempo y en qué te quedaste;
  - pinta las orillas de la pantalla de azul suave (no tapa, deja pasar los clics y no sale en capturas);
  - cada 15 min te recuerda respirar, tomar agua y estirarte;
  - pregunta si sigues con lo tuyo cuando pasas más de 30 s en YouTube, TikTok y similares;
  - al terminar pregunta «¿En qué te quedaste?» y muestra tu resumen de la semana.
- Tablero: **Seguir con…** tus últimos temas (▶ para empezar otra vez).

### Cambiado
- La barra ahora tiene 4 herramientas: PDF, Modo enfoque, Captura inteligente y Pregúntale a Brooh.
- **Tareas y entregas** queda en pausa (sin botón; tus tareas guardadas no se borran).
- **🎯 Metas**: agrupa tus tareas en metas con color (ej. «Pasar Cálculo»). Cada meta muestra su avance (2/5) y
  al terminar todas sus tareas Brooh hace una fiesta con confeti.
- **☀ Mi día**: las 3 tareas más urgentes. La lista de tareas tiene un filtro (Mi día → Todas → cada meta).
- **Tablero de Brooh**: al despertar a Brooh (sin música) se ve tu racha 🔥, los minutos de enfoque de hoy,
  Mi día con palomita para marcar, tu nivel ⭐ y el botón 🌿 Respirar.
- **Brooh habla**: burbujas cortas para saludar, felicitar, avisar entregas y animarte (se callan con No molestar
  y en pantalla completa).
- **Racha, XP y niveles**: ganas experiencia al enfocarte y al terminar tareas.
- **Botones por tarea** (al pasar el mouse): **5'** (Solo 5 minutos), ⏱ (Pomodoro con esa tarea),
  🤖 **Estoy atascado** (abre tu IA con un plan para dividir la tarea) y 🗑.
- **🌿 Respira conmigo**: 1 minuto de respiración guiada (inhala 4 s, sostén 2 s, exhala 6 s).
- **Chat: botones rápidos** que usan lo que copiaste: Explícamelo, Hazme examen, Paso a paso, Resúmelo, Revísalo.
- **✂️ Captura inteligente** (botón nuevo de la barra): **Recortar pantalla** congela la pantalla, arrastras un
  rectángulo y eliges: **Copiar texto** (lee el texto con el OCR que trae Windows, sin internet), Copiar imagen,
  Guardar (en Imágenes › Brooh), **Llevar a PDF** (abre la ventanilla con la imagen) o **Preguntar a mi IA**.
  Además, **"Copiado hace poco"**: lo último que copiaste (textos e imágenes) para pegarlo otra vez; solo en memoria.
- **💬 Pregúntale a Brooh** (ya no dice "Próximamente"): una ventana con **tu** IA —Claude, ChatGPT o Gemini— usando
  tu propia cuenta. Inicias sesión una vez y Brooh la recuerda (`~/.brooh/navegador`); cada IA tiene su pestaña;
  ↗ abre la misma página en tu navegador. El botón 💬 la abre y la cierra sin perder la conversación.
- La barra ahora tiene **5 herramientas**: PDF, Pomodoro, Tareas, Captura y Pregúntale a Brooh.
- **✓ Tareas y entregas** (botón ✓ de la barra; ya no dice "Próximamente"):
  - Agrega pendientes con ＋, escribe y escoge la fecha: Hoy, Mañana, 3 días, 1 semana, Sin fecha u Otra (calendario).
  - Lista ordenada por fecha con etiquetas de color: **Atrasada** (rojo), **Hoy** (ámbar), Mañana / día de la semana.
  - Al completarla: el círculo se llena, la palomita se dibuja, el texto se tacha y Brooh se alegra. La rueda baja la lista.
  - Al pasar por una tarea: ⏱ **estudiar con el Pomodoro** (los minutos se suman a la tarea) y 🗑 borrar.
  - Brooh se **preocupa** si hay algo para hoy o atrasado; dormido muestra un **"!"** que late junto al mando.
  - La isla Hoy marca con un puntito los días con entregas y dice cuántas hay esta semana.
  - Una notificación al día con lo que vence hoy (no con No molestar). Todo se guarda en `~/.brooh/tareas.json`.
- Modo juego: si falta PresentMon o el permiso de Windows, Brooh lo explica una vez con una notificación (la barra no se puede tocar).
- **Adelantar o atrasar la canción:** toca la barra de progreso (isla de música, panel despierto e isla de estudio).
- **Abrir la app de música:** toca la portada o el nombre de la canción ("Abrir en Spotify ↗") y la app se pone al frente.
- **Isla de estudio → Volver a Brooh:** nuevo botón (un mandito) que esconde la isla sin parar el Pomodoro ni la música,
  para usar las herramientas PDF. El ⏱ de Brooh dice cuánto falta y te regresa; al terminar el periodo la isla vuelve sola.
- **Botones rápidos junto al mando** (salen al acercar el mouse, debajo de Brooh dormido):
  - **▴ Enrollar:** Brooh y sus islas se enrollan hacia arriba y solo se asoman **sus ojitos** en una cejita
    (te miran y parpadean). No despierta al pasar el mouse; tócalos para mostrarlo. Se recuerda al reiniciar.
  - **Guardar islas:** manda las islas a rayitas al instante (o las vuelve a mostrar).
  - **🌙 No molestar:** Brooh no despierta al pasar el mouse (solo con clic) y no manda avisos; una lunita lo indica.
  Los botones salen uno tras otro con rebote y se hunden al apretarlos.
- **Islas discretas:** si una ventana usa la parte de arriba de la pantalla (Chrome con pestañas, Word maximizado…),
  las islas se guardan en **rayitas** finas con una lucecita de su color y dejan libres las pestañas; lleva el mouse
  al borde de arriba para sacarlas. Es una **opción**: por defecto las islas siempre se ven; en Opciones → Islas →
  **Con pestañas** eliges Siempre visibles, Discretas o Escondidas.
  El mando de Brooh nunca se esconde.
- Las islas dicen qué son al pasar el mouse ("Tu música · toca para ver más"…).
- **Ciudad del clima:** al extender la isla Hoy, toca el nombre de la ciudad (✎) para escribir otra.
- Brooh **se hace a un lado** mientras hay un video, juego o presentación en pantalla completa en su monitor
  (se desvanece, no se despierta encima y vuelve al salir).
- **Isla Rendimiento** (a la derecha de Hoy): compacta muestra el % de CPU y un puntito de estado (verde, amarillo
  o rojo); extendida muestra CPU, GPU, RAM (usada / total), red (bajada y subida en Mbps) y disco, con barritas de color.
  CPU, RAM, disco y red con psutil; GPU con los contadores de Windows (motores 3D).
- **Modo juego** (Opciones → Islas): al jugar en pantalla completa aparece una barra en la esquina con **FPS**, CPU,
  GPU y RAM; los clics la atraviesan. Los FPS se miden con PresentMon (gratis, de Intel), que Brooh ofrece descargar
  de su página oficial; la primera vez pide a Windows el permiso de "registro de rendimiento".
- La ventana de Brooh mide ahora 1000 de ancho para que quepan tres islas.
- **Isla Hoy** junto a Brooh dormido (a la derecha del mando): compacta muestra la hora y el clima
  (`11:41 AM | ☁ 24°`); al tocarla se extiende con la hora grande, tu ciudad, la fecha, la semana con hoy marcado
  y el clima de ahora y de las próximas horas. El clima viene de Open-Meteo (gratis, sin cuenta) cada 20 minutos;
  la ciudad sale de la zona horaria de Windows. Iconos del clima dibujados (nítidos a cualquier tamaño).
- **Opciones → Islas**: una pantalla para encender o apagar cada isla (Música, Hoy, Rendimiento, Modo juego). La fila "Mostrar mi música"
  de Opciones pasó a esta pantalla. Solo una isla se extiende a la vez.
- **Tu música en Brooh** (Spotify y otras apps de música; los videos del navegador como YouTube no cuentan):
  - **Dormido:** mientras suena una canción salen dos alitas junto al trapecio: la portada girando como disco
    con el nombre de la canción, y un ecualizador que baila. Al pausar, se esconden solas.
  - **Despierto:** los ojos se hacen a un lado y aparece un panel con portada, canción, artista, ⏮ ⏯ ⏭,
    progreso y **volumen** (barrita que se arrastra o rueda del mouse; 🔈 para silenciar). El volumen es solo
    el de la app de música (con pycaw); si no está instalado, usa − / + con el volumen de Windows.
  - Se puede quitar en **Opciones → Mostrar mi música**.
  - **Dos estilos** (Opciones → Vista → Música): **Clásica** (alitas y panel) o **Al ritmo**:
    - Dormido: **isla de música** a la izquierda del mando (primera de las "islas de Brooh"). Brooh sigue dormido
      con sus ojitos cerraditos que se mecen con el ritmo y notitas ♪ en vez de z. Compacta: portada, canción y
      ecualizador. Al tocarla **se extiende suave**: portada grande, progreso (1:42 / -2:19), ⏮ ⏯ ⏭ y volumen;
      se encoge sola si quitas el mouse. Se pinta con el **color de la portada**. Se usa sin despertar a Brooh.
    - Despierto: música a la izquierda (portada grande, canción, artista, controles, progreso con tiempos),
      los ojos a la derecha bailando y un **volumen parado** a la orilla (arrástralo; abajo 🔈 silencia).
    - Ventanilla: no muestra la música, pero los ojos de Brooh también bailan.
    - El ritmo se mide de verdad con el medidor de sonido de Windows (pycaw); si no, sigue un pulso de 120 por minuto.
  - La ventana de Brooh ahora mide 800 de ancho (los lados son transparentes y dejan pasar los clics) para que
    quepa la isla de música junto al mando.
  - La isla de Pomodoro ahora también lee solo apps de música.
- **Isla de estudio: Pomodoro + música** (botón ⏱ en la barra, en el lugar de 🔔 Recordatorios):
  - Brooh se estira a los lados: **música** a la izquierda (portada, canción, artista, ⏮ ⏯ ⏭ y progreso),
    sus **ojos** en medio y el **reloj** a la derecha (anillo, tiempo, fase, sesión 2 de 4, ⏸ ⏭ ■).
  - Ritmos: 25/5 (clásico), 50/10 (largo) o a tu gusto; cada 4 sesiones, un descanso largo de 15 min.
  - **Sesiones a tu gusto** (1 a 8). Al terminar la última, Brooh celebra "¡Terminaste! 🎉" (con ▶ para otra ronda).
  - **5 alarmas** para elegir con ◂ ▸ (y ▶ para escucharla): Campanita, Marimba, Digital, Suave o Sin sonido.
    Brooh crea los sonidos él mismo (no se descarga nada); se repiten dos veces para que se escuchen bien.
  - **No se duerme** mientras estudias; para cerrarla hay que tocar ✕ dos veces.
  - **3 diseños** (⇄): música · Brooh · reloj, reloj · Brooh · música, o solo el reloj (se recuerda).
  - **Persiana** (▴): se enrolla en una barrita delgada arriba (tiempo, fase y canción). Al terminar cada
    periodo **se abre sola, suena y avisa** (también en la bandeja) y luego se vuelve a enrollar.
  - Brooh pone cara concentrada al estudiar, feliz en el descanso y sorprendida cuando avisa.
  - La música se lee del **control de medios de Windows** (Spotify, YouTube en el navegador...), sin cuenta.
    Usa los paquetes `winrt-*` (los instala `probar.bat`); si faltan, el Pomodoro funciona igual.
- **Firmar PDF** (nueva acción en la ventanilla):
  - Tres formas: **Dibujar** con el mouse en un cuadro blanco, **Escribir** tu nombre (se ve con letra de firma)
    o **Pegar** la foto de tu firma (Ctrl+V o "Elegir imagen…"); a la foto se le quita el fondo blanco sola.
  - Tinta azul o negra. Tocas la página donde va, la **arrastras** y la **estiras** de la esquina (no se deforma).
  - Se guarda como `archivo (firmado).pdf`; la firma queda nítida y con fondo transparente.
- **Documentos largos, una hoja a la vez**: con más de 6 páginas se abre en modo Lectura con la hoja completa,
  y **cada movimiento de la rueda pasa a la siguiente hoja** (también ↓ ↑, AvPág/RePág, Espacio, Inicio, Fin).
- **Vista previa real de Word, Excel y PowerPoint**: al darle un documento a la ventanilla, Brooh lo convierte
  "en secreto" a una carpeta temporal y enseña **sus páginas de verdad** (con un documento: todas sus páginas;
  con varios: la primera de cada uno y cuántas páginas tiene). Mientras se prepara, la hoja "respira" y dice
  "Preparando vista previa…".
  - Al darle **Convertir**, lo que ya está preparado solo se copia: es casi instantáneo.
  - Si le das Convertir antes de que termine la vista previa, espera a que termine y sigue solo.
- **Zoom como un visor de verdad** en la ventanilla (sirve igual con 2 páginas que con 900):
  - Dos modos: **▦ Hojas** (cuadrícula, para ver todo el documento) y **▯ Lectura** (una hoja debajo de otra,
    para leer; "Página 3 de 926" flotando abajo).
  - Las hojas tienen **su forma real** (ya no viven en cuadros cuadrados con espacio de sobra).
  - **100% en Lectura = Ajustar al ancho**. Menú del % con: Hoja completa · Ajustar al ancho · 50 · 75 · 100 ·
    125 · 150 · 200 · 300 · 400. Ctrl + rueda y − / + saltan entre esos pasos; Ctrl 0 = 100%.
  - Al hacer zoom, lo que está bajo el mouse **se queda quieto**. El modo y el zoom de cada uno se recuerdan.
  - Las páginas se dibujan en el tiempo que sobra de cada cuadro (sin trabarse) y con la nitidez de su tamaño.

### Corregido
- Al enrollar a Brooh, las islas se corrían a la izquierda; ahora todo sube junto, con un rodillo de persiana.
- Las islas guardadas (rayitas) también se corrían a la izquierda al guardarse: ahora **suben enrollándose en cascada**
  (música, Hoy, Rendimiento) y **bajan con rebote**, como gelatina. Enrollar y desenrollar a Brooh también rebota (resorte).
- Cerrar Brooh con el Modo juego prendido podía arrancar un lector nuevo justo al salir (riesgo de cierre con error).
- Al cerrar con internet lento, el lector del clima ya no se queda esperando.
- Música sin duración (radio, en vivo): muestra "En vivo" en vez de `0:00 / -0:00`.
- Si la ciudad del clima no existe, lo dice y no reintenta cada 2 minutos.
- El texto de Opciones → Islas ya no se corta.
- Pantalla completa: una ventana maximizada normal (con barra de título) no cuenta, aunque la barra de tareas se oculte sola.
- El Modo juego ya no confunde presentaciones, reproductores de video, Zoom, Teams o Discord con juegos.
- El medidor de sonido de la música se busca cada 10 s (antes 3 s) para evitar tirones.
- Al actualizar, la música pasa una sola vez al estilo **Al ritmo** (islas): las configuraciones viejas guardaban "Clásica" aunque nadie la hubiera escogido.
- **Fondo negro al encender la computadora**: Brooh arrancaba antes de que Windows terminara de preparar el escritorio
  y sus partes transparentes salían negras. Ahora, cuando lo abre Windows al encender, espera a que el escritorio
  esté listo (barra de tareas + transparencias). El comando guardado se actualiza solo.
- Si Windows maximiza la ventanilla por su cuenta (arrastrarla al borde de arriba o Win + ↑), se usa el maximizar
  de Brooh y "Restaurar" la regresa a su tamaño de antes.

### Cambiado
- **Logo**: ojos más grandes (como los de Brooh despierto) y con su brillito de vidrio.
- La carpeta del código ahora se llama **`Brooh/`** (antes `Broo/`).
- **3 herramientas PDF nuevas** en la ventanilla:
  - **Quitar páginas**: tocas las que sobran (se marcan con una ✕ roja) y sale una copia sin ellas.
  - **Ordenar páginas**: arrastras las páginas a su nuevo lugar (o "Invertir orden").
  - **Hacer más ligero** (para correo o WhatsApp): Un poco · Equilibrado · Al máximo. Dice cuánto pesaba y cuánto pesa.
- **Convertir a PDF mucho más rápido**: abre Word/PowerPoint/Excel (o LibreOffice) **una sola vez** para todos
  los archivos, en lugar de abrir y cerrar el programa por cada uno. Si tienes Microsoft Office lo usa primero.
  Nunca sobrescribe: si `Carta.pdf` ya existe, crea `Carta (2).pdf`.
- **Más textura en Brooh**: ojos con volumen y brillo, vidrio con grano, reflejo y una luz azul que respira.
- **Expresiones**: curioso (llega un archivo), concentrado (trabajando), feliz con cachetes (listo),
  sorprendido (error) y con sueño (si no mueves el mouse un rato).
- Ventanilla, más fácil de usar (revisión como usuario):
  - 👁 para **ver la contraseña** mientras la escribes.
  - **Orden al unir**: ↑ ↓ en cada archivo; la vista los numera en ese orden.
  - PDF con muchas páginas: barra a la derecha, "10–18 de 42", **Shift+clic** para elegir varias seguidas,
    "Todas" y "Ninguna".
  - **Restablecer** al girar u ordenar.
  - Al terminar: **Abrir PDF**, Abrir carpeta, **Seguir con este PDF** u Otro archivo.
  - Al minimizar la ventanilla, Brooh vuelve a aparecer arriba (y el botón 📄 te regresa a ella).
  - Nombres al dejar el mouse encima (—, □, ✕, ↑, ↓, ↺, 👁 y la descripción de cada acción).
  - **Esc**: primero quita la selección; si no hay nada, cierra.
- **Modo ventanilla** (el 3er modo de Brooh: dormido → despierto → ventanilla). Cuando le das archivos,
  la pantallita de arriba se transforma (con animación) en una ventanilla:
  - **Izquierda**: las opciones; al elegir una, sus controles se despliegan debajo.
  - **Derecha**: vista previa en vivo con las páginas reales y el nombre del archivo que va a salir.
  - Un PDF: Rotar (las páginas giran), Dividir (tocas páginas o "Cada una sola"), Imágenes, Contraseña.
  - Word, Excel, fotos: lista con el estado de cada archivo (✓ / convirtiendo / en espera), unir en uno,
    agregar o quitar archivos, y la vista muestra cómo va.
  - Es una ventana de verdad: **minimizar, maximizar/restaurar, cerrar, mover y estirar**; aparece en la barra
    de tareas. Doble clic arriba maximiza. Se le pueden soltar más archivos encima.
  - Brooh sigue vivo: parpadea, sigue el mouse, mira la vista mientras trabaja y pone ojos felices al terminar.
  - Al cerrarla se encoge de regreso y Brooh vuelve arriba.
  - Nombres que todos entienden, con una línea de qué hace cada uno: **Separar páginas**, **Girar páginas**,
    **Convertir en imágenes**, **Poner/Quitar contraseña**.
  - **Girar solo las páginas que elijas** (tocas las páginas; sin elegir, se giran todas). Cada página recuerda su giro.
  - Mientras trabaja, la vista **marca página por página** cuál está trabajando (✓ las listas), para que veas qué hace.
  - Maximizada, las páginas se ven grandes y con más detalle.
  - "Junto al original" ahora dice dónde: **"Guardar en: Descargas"** (la carpeta de tu archivo).
- **Tema claro**: Opciones → Vista → ◐ Tema. Brooh parpadea y, con los ojos cerrados, cambia de color.
  Se recuerda para la próxima vez. Versión clara de todas las imágenes (dormido y pantalla).
- **Herramientas PDF** (antes "Convertir a PDF"). **Brooh adivina** qué quieres hacer según lo que sueltes:
  - Documentos o imágenes → **Convertir** (y opcionalmente unir en uno).
  - Varios PDF → **Unir PDFs**.
  - Un PDF → muestra sus páginas y 4 acciones: **Dividir** (todas las páginas o un rango como `1-3, 5`),
    **Rotar** (90° derecha/izquierda o 180°), **Imágenes** (cada página a PNG) y **Contraseña** (poner o quitar).
- **Convertir a PDF** (antes "Word a PDF") ahora acepta Word, PowerPoint, Excel, texto e imágenes
  (`.doc .docx .odt .rtf .txt .ppt .pptx .odp .xls .xlsx .ods .csv .png .jpg .jpeg .bmp .gif .webp`).
  - **Elegir dónde guardar** los PDF (📁), o volver a "junto al original" (↺).
  - **Unir en un solo PDF** varios archivos (también acepta PDF para unirlos).
  - Progreso "Convirtiendo 2 de 5" con barrita.
  - Nunca sobrescribe: si el PDF unido ya existe, agrega (2), (3)...
- **Modo depuración** (`probar.bat` lo activa): muestra en la consola todo lo que pasa. Opcional
  (`BROOH_ZONAS=1`): marca las zonas clicables con su nombre y el estado de Brooh.
- **Registro** `~/.brooh/brooh.log` (reemplaza a `errores.log`): acciones, conversiones y errores.
  Los errores inesperados también quedan registrados.
- `requirements.txt` con las librerías del proyecto.
- **Logo nuevo**: Brooh oscuro en relieve con ojos que brillan, en un cuadro redondeado. Versión más marcada
  para tamaños chiquitos (bandeja). Script `Broo/diseño/generar_icono.py` (crea `brooh.ico` y `Frames/icono.png`).
- Nuevo Brooh **despierto**: al despertar, su trapecio crece hasta convertirse en una **pantalla de vidrio oscura**.
  - En reposo, los ojos de Brooh (parpadean y siguen al mouse).
  - **Barra de botones** abajo: 📄 Word a PDF, 🔔 Recordatorios, ✓ Tareas, 💬 Pregúntale a Brooh,
    ⚙ Opciones y ⏻ Salir. Las herramientas que aún no existen muestran "Próximamente" y se sacuden.
  - Al elegir algo, los ojos se hacen chiquitos en la esquina y la pantalla muestra esa opción; ✕ regresa.
  - **Opciones**: interruptores (abrir al pasar el mouse, iniciar con Windows, moverlo libremente)
    y **Vista** (Tema, Centrar, Ocultar).
  - Botón presionado: hundido con aro de luz azul.
- Script `Broo/diseño/generar_despierto.py` (genera la pantalla: `despierto_base.png` y `despierto_silueta.png`).
- Nuevo Brooh **dormido**: descansa en un trapecio invertido neumórfico pegado al borde superior de la pantalla,
  en relieve, con los ojos cerrados que brillan y "respiran", y sus "z".
- Script `Broo/diseño/generar_dormido.py` que genera las imágenes del estado dormido (`dormido_base.png`,
  `dormido_ojos.png`) con sus sombras ya calculadas.
- Inventario en forma de rueda: un semicírculo se despliega y las herramientas salen una por una
  con animación de rebote. Las casillas brillan al pasar el mouse y muestran su nombre en el centro.
- Casillas "Próximamente" (Recordatorios, Tareas del día, Pregúntale a Brooh, Unir PDFs) que se
  sacuden al hacer clic.
- Lista `INVENTARIO` en `main.py` para agregar herramientas nuevas con una sola línea.
- Límite de tiempo de 120 s por documento al convertir a PDF.
- Registro de errores en `~/.brooh/errores.log`.
- `probar.bat` para ejecutar Brooh desde el código sin construir el `.exe`.
- `actualizarBrooh.bat` crea accesos directos en el Escritorio y en el menú Inicio.
- README, documentación en `docs/` y este registro de cambios.

### Cambiado
- Todos los colores están en dos paletas (`TEMAS`) con nombres que dicen para qué sirven; no quedan colores sueltos.
- Los scripts `generar_dormido.py` y `generar_despierto.py` crean las imágenes de los dos temas (`*_claro.png`).
- **Código reorganizado** con nombres claros y un índice al inicio de `main.py` (7 secciones).
  Ej.: `p` → `apertura`, `pv` → `velocidad_apertura`, `cola` → `archivos_en_espera`, `Isla` → `Brooh`.
- La barra de botones tiene fondo propio, los botones crecen un poco al pasar el mouse y muestran su nombre.
- Íconos más claros (documento con esquina doblada, palomita en círculo, globo con puntitos).
- Pantallas más ordenadas: márgenes iguales, títulos, secciones GENERAL / VISTA en Opciones,
  descripción en las herramientas "Próximamente".
- La configuración usa nombres nuevos (`mover_libre`, `posicion`); la anterior se migra sola.
- Brooh dormido despierta solo cuando el mouse toca exactamente el trapecio (antes, un área rectangular más grande).
- La isla dormida mide 100 × 46 y queda pegada al borde superior (`MARGEN_SUPERIOR = 0`).
- El personaje cambia de nombre: **Broo → Brooh**. La configuración y el inicio automático
  anteriores se migran solos.
- La conversión con Microsoft Word ahora usa PowerShell, abre el documento en solo lectura
  y sin avisos.
- LibreOffice usa un perfil temporal propio para no chocar con una ventana de LibreOffice abierta.
- `actualizarBrooh.bat` construye en `%LOCALAPPDATA%\Brooh_construccion`, fuera de OneDrive.
- `actualizarBrooh.bat` usa `python -m PyInstaller` e instala las dependencias si faltan.

### Quitado
- La isla rectangular y el inventario en forma de rueda (reemplazados por la pantalla).
- Dependencia de `docx2pdf`.

### Corregido
- La zona del botón ↺ no coincidía con su dibujo (encontrado con el modo depuración).
- Word a PDF fallaba en el `.exe` con `'NoneType' object has no attribute 'write'`.
- Word a PDF se quedaba congelado en "Convirtiendo..." al reintentar.
- `actualizarBrooh.bat` fallaba con "pyinstaller no se reconoce como un comando".
- La construcción fallaba con "Acceso denegado" por la sincronización de OneDrive.

## [0.1.0] - 2026-11-28

Primera versión (con el nombre Broo).

### Agregado
- Isla flotante sin bordes en la parte superior de la pantalla, con animación tipo resorte.
- Mando animado que duerme, despierta y parpadea.
- Inventario con la herramienta Word a PDF (arrastrar o elegir archivos `.doc` / `.docx`).
- Configuración: abrir al pasar el mouse, mover libremente, iniciar con Windows,
  ocultar, centrar y salir.
- Ícono en la bandeja del sistema.

[Sin publicar]: https://github.com/AlanMartinezzzz/MyBrooh/compare/v1.0.0-beta.4...HEAD
[1.0.0-beta.4]: https://github.com/AlanMartinezzzz/MyBrooh/compare/v1.0.0-beta.3...v1.0.0-beta.4
[1.0.0-beta.3]: https://github.com/AlanMartinezzzz/MyBrooh/compare/v1.0.0-beta.2...v1.0.0-beta.3
[1.0.0-beta.2]: https://github.com/AlanMartinezzzz/MyBrooh/compare/v1.0.0-beta.1...v1.0.0-beta.2
[1.0.0-beta.1]: https://github.com/AlanMartinezzzz/MyBrooh/compare/605378c...v1.0.0-beta.1
[0.1.0]: https://github.com/AlanMartinezzzz/MyBrooh/commit/605378c
