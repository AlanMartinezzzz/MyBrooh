"""Lecciones de Maestro Brooh (inglés). Contenido original, revisado a mano.

La IA NUNCA inventa las reglas: salen de aquí. Cada misión sigue el método inductivo:
  1. Observa  -> ejemplos (lo importante va entre **asteriscos**)
  2. Descubre -> ¿cuál es la regla? (4 opciones; la primera es la correcta, Brooh las revuelve)
  3. Regla    -> la confirmación en español + ojo con las excepciones
  4. Practica -> completar frases (la primera opción es la correcta)

Rutas: "general" y "sistemas" (Ingeniería en Sistemas). Lo que no tiene ruta propia es igual para todas.
Niveles según el Marco Común Europeo (MCER): por ahora el Mundo 1 = A1.
"""

RUTAS = {
    "general": ("General", "Viajes, series y el día a día"),
    "sistemas": ("Ingeniería en Sistemas", "Código, errores, reuniones y entrevistas"),
}

MUNDOS = [
    {"id": 1, "nivel": "A1", "nombre": "Primeros pasos"},
    {"id": 2, "nivel": "A2", "nombre": "Próximamente"},
    {"id": 3, "nivel": "B1", "nombre": "Próximamente"},
]

MISIONES = [
    {
        "id": "a1_articulos",
        "titulo": "a / an",
        "ejemplos": {
            "general": ["**a** book", "**an** apple", "**a** house", "**an** umbrella"],
            "sistemas": ["**a** server", "**an** error", "**a** database", "**an** app"],
        },
        "pregunta": "¿Cuándo se usa «a» y cuándo «an»?",
        "opciones": [
            "«an» si la palabra empieza con sonido de vocal; «a» si empieza con sonido de consonante",
            "«an» es para plurales y «a» para una sola cosa",
            "«a» es para cosas grandes y «an» para cosas pequeñas",
            "«an» solo se usa con palabras técnicas",
        ],
        "pista": "Fíjate en la primera letra de la palabra que sigue: apple, umbrella, error, app…",
        "regla": "Usa «an» cuando la palabra empieza con SONIDO de vocal y «a» cuando empieza con sonido de "
                 "consonante. Lo que cuenta es cómo suena, no cómo se escribe.",
        "ojo": ["a **user** (suena «iúser»: empieza con sonido de consonante)",
                "an **hour** (la h no suena: empieza con sonido de vocal)"],
        "practica": {
            "general": [
                {"frase": "I want ___ orange.", "opciones": ["an", "a"], "es": "Quiero una naranja."},
                {"frase": "She has ___ car.", "opciones": ["a", "an"], "es": "Ella tiene un carro."},
                {"frase": "That is ___ good idea.", "opciones": ["a", "an"], "es": "Esa es una buena idea."},
            ],
            "sistemas": [
                {"frase": "I got ___ email from the client.", "opciones": ["an", "a"], "es": "Recibí un correo del cliente."},
                {"frase": "We need ___ new laptop.", "opciones": ["a", "an"], "es": "Necesitamos una laptop nueva."},
                {"frase": "There is ___ update for the app.", "opciones": ["an", "a"], "es": "Hay una actualización para la app."},
            ],
        },
    },
    {
        "id": "a1_to_be",
        "titulo": "am / is / are",
        "ejemplos": {
            "general": ["I **am** a student.", "She **is** my sister.", "The movie **is** long.", "They **are** friends."],
            "sistemas": ["I **am** a developer.", "She **is** a tester.", "The server **is** down.", "They **are** engineers."],
        },
        "pregunta": "¿Cuál es la regla para am, is y are?",
        "opciones": [
            "«am» con I · «is» con he, she, it (o una cosa) · «are» con we, you, they",
            "«is» es para el pasado y «are» para el futuro",
            "«are» solo se usa con cosas, nunca con personas",
            "«am» sirve con todas las personas",
        ],
        "pista": "Mira qué palabra va justo antes de cada verbo: I, She, The server, They.",
        "regla": "El verbo «to be» (ser o estar) cambia según quién: I **am** · he / she / it **is** · "
                 "we / you / they **are**. Una cosa sola (the server, the movie) usa **is**.",
        "ojo": ["You **are** — aunque sea una sola persona, «you» siempre usa «are».",
                "Contracciones: I'm, she's, they're (igual de correctas y más naturales al hablar)."],
        "practica": {
            "general": [
                {"frase": "We ___ at home.", "opciones": ["are", "is", "am"], "es": "Estamos en casa."},
                {"frase": "My mom ___ a teacher.", "opciones": ["is", "are", "am"], "es": "Mi mamá es maestra."},
                {"frase": "I ___ hungry.", "opciones": ["am", "is", "are"], "es": "Tengo hambre."},
            ],
            "sistemas": [
                {"frase": "The tests ___ green.", "opciones": ["are", "is", "am"], "es": "Las pruebas están en verde."},
                {"frase": "The API ___ slow today.", "opciones": ["is", "are", "am"], "es": "La API está lenta hoy."},
                {"frase": "I ___ the new developer.", "opciones": ["am", "is", "are"], "es": "Soy el nuevo desarrollador."},
            ],
        },
    },
    {
        "id": "a1_plurales",
        "titulo": "Plurales -s / -es",
        "ejemplos": {
            "general": ["one dog → two dog**s**", "one bus → two bus**es**", "one watch → two watch**es**", "one book → two book**s**"],
            "sistemas": ["one bug → two bug**s**", "one class → two class**es**", "one box → two box**es**", "one file → two file**s**"],
        },
        "pregunta": "¿Cuándo se agrega -es en vez de -s?",
        "opciones": [
            "-es si la palabra termina en s, sh, ch, x o z; si no, solo -s",
            "-es para cosas grandes y -s para cosas pequeñas",
            "Siempre se agrega -es",
            "-s solo se usa con personas",
        ],
        "pista": "Mira cómo terminan bus, watch, class y box.",
        "regla": "La mayoría de palabras solo agrega **-s**. Si termina en **s, sh, ch, x o z**, agrega **-es** "
                 "(así se puede pronunciar).",
        "ojo": ["Consonante + y → **-ies**: city → cities, query → queries.",
                "Algunos son irregulares: person → people, child → children."],
        "practica": {
            "general": [
                {"frase": "I have two ___. (dish)", "opciones": ["dishes", "dishs", "dishies"], "es": "Tengo dos platos."},
                {"frase": "There are four ___. (chair)", "opciones": ["chairs", "chaires", "chairies"], "es": "Hay cuatro sillas."},
                {"frase": "Those ___ are expensive. (watch)", "opciones": ["watches", "watchs", "watchies"], "es": "Esos relojes son caros."},
            ],
            "sistemas": [
                {"frase": "We installed two ___. (patch)", "opciones": ["patches", "patchs", "patchies"], "es": "Instalamos dos parches."},
                {"frase": "The repo has three ___. (script)", "opciones": ["scripts", "scriptes", "scripties"], "es": "El repositorio tiene tres scripts."},
                {"frase": "She sent two ___. (fix)", "opciones": ["fixes", "fixs", "fixies"], "es": "Ella mandó dos arreglos."},
            ],
        },
    },
    {
        "id": "a1_presente",
        "titulo": "Presente: la -s de he / she / it",
        "ejemplos": {
            "general": ["I **play** soccer.", "He **plays** soccer.", "They **live** here.", "She **lives** here."],
            "sistemas": ["I **write** code.", "She **writes** code.", "They **test** apps.", "He **tests** apps."],
        },
        "pregunta": "¿Qué pasa con el verbo en presente?",
        "opciones": [
            "Con he, she, it el verbo lleva -s; con I, you, we, they no cambia",
            "Con they el verbo lleva -s",
            "Con I el verbo lleva -s",
            "El verbo nunca cambia",
        ],
        "pista": "Compara «I write» con «She writes». ¿Quién está antes del verbo que cambió?",
        "regla": "En presente simple, con **he, she, it** (o una sola persona o cosa) el verbo lleva **-s**. "
                 "Con I, you, we, they se queda igual.",
        "ojo": ["Si termina en s, sh, ch, x u o → **-es**: watch → watches, go → goes.",
                "«have» es especial: he **has**."],
        "practica": {
            "general": [
                {"frase": "She ___ in Guatemala.", "opciones": ["lives", "live"], "es": "Ella vive en Guatemala."},
                {"frase": "They ___ soccer on Sundays.", "opciones": ["play", "plays"], "es": "Ellos juegan fútbol los domingos."},
                {"frase": "He ___ movies at night.", "opciones": ["watches", "watchs", "watch"], "es": "Él ve películas en la noche."},
            ],
            "sistemas": [
                {"frase": "My boss ___ the code every day.", "opciones": ["reviews", "review"], "es": "Mi jefe revisa el código todos los días."},
                {"frase": "We ___ on Fridays.", "opciones": ["deploy", "deploys"], "es": "Publicamos los viernes."},
                {"frase": "The app ___ sometimes.", "opciones": ["crashes", "crashs", "crash"], "es": "La app a veces se cae."},
            ],
        },
    },
    {
        "id": "a1_negativo",
        "titulo": "don't / doesn't",
        "ejemplos": {
            "general": ["I **don't** eat meat.", "She **doesn't** eat meat.", "We **don't** have class.", "He **doesn't** have class."],
            "sistemas": ["I **don't** use Windows.", "She **doesn't** use Mac.", "They **don't** work on Sundays.", "He **doesn't** work on Sundays."],
        },
        "pregunta": "¿Cómo se dice «no» en presente?",
        "opciones": [
            "«doesn't» con he, she, it y el verbo va sin -s; «don't» con I, you, we, they",
            "«doesn't» con todas las personas",
            "«don't» con he, she, it",
            "Después de «doesn't» el verbo lleva -s",
        ],
        "pista": "Mira quién va con doesn't (She, He) y fíjate que el verbo que sigue no tiene -s.",
        "regla": "Para negar en presente: I / you / we / they + **don't** + verbo. He / she / it + **doesn't** + verbo "
                 "**sin -s** (la -s ya va en «doesn't»).",
        "ojo": ["Correcto: She doesn't **use**. Incorrecto: She doesn't uses.",
                "don't = do not · doesn't = does not."],
        "practica": {
            "general": [
                {"frase": "My brother ___ eat meat.", "opciones": ["doesn't", "don't"], "es": "Mi hermano no come carne."},
                {"frase": "We ___ have class today.", "opciones": ["don't", "doesn't"], "es": "No tenemos clase hoy."},
                {"frase": "He doesn't ___ English.", "opciones": ["speak", "speaks"], "es": "Él no habla inglés."},
            ],
            "sistemas": [
                {"frase": "The server ___ respond.", "opciones": ["doesn't", "don't"], "es": "El servidor no responde."},
                {"frase": "I ___ understand the error.", "opciones": ["don't", "doesn't"], "es": "No entiendo el error."},
                {"frase": "She doesn't ___ meetings.", "opciones": ["like", "likes"], "es": "A ella no le gustan las reuniones."},
            ],
        },
    },
]

JEFES = {
    1: {
        "nombre": {"general": "Conociendo a alguien", "sistemas": "La daily meeting"},
        "situacion": {
            "general": "Acabas de conocer a alguien en una fiesta. Te hace preguntas sencillas sobre ti.",
            "sistemas": "Es tu primera daily meeting. Tu líder te pregunta qué hiciste, qué harás y si tienes problemas.",
        },
        "temas": "a/an, am/is/are, plurales, presente con -s, don't/doesn't",
        "turnos": 5,
    },
}
