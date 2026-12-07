# Taco Trouble

Un arcade espacial con sabor a taco: sobrevive oleadas, mejora tu nave y juega
a solas o con alguien en el mismo teclado.

## Descargar y jugar

En Windows, descarga `TacoTrouble.exe` desde
[la última versión publicada](https://github.com/Leined18/1-game/releases/latest)
y ábrelo con doble clic. No necesitas instalar Python ni ejecutar comandos.
El ejecutable se distribuye sin firma digital; Windows puede advertir que el
editor es desconocido. Descárgalo solo desde la página oficial del proyecto.

## Modos de juego

- **Solo:** campaña roguelite PvE por habitaciones, con rutas, tesoros y mejoras.
- **Cooperativo local:** dos pilotos exploran juntos y comparten experiencia,
  tesoros y mejoras.
- **Versus local:** combate de dos jugadores, cada uno con su lado de la arena y
  tres vidas.

En PvE empiezas en la nave: despeja cuatro habitaciones y elige una de tres
puertas visibles: izquierda, derecha o frente. Cada selección ofrece tres
destinos aleatorios distintos entre combate, jefe, mejora aleatoria, elección
entre tres mejoras o tesoro. La ruta de combate añade un enemigo; el jefe es más
duro y recompensa con más XP y puntos; los suministros evitan el combate, pero
no dan XP. Acércate a una puerta para abrirla y entrar. Después despega una
travesía espacial con formaciones más pequeñas, resistentes y progresivas.

La cocina espacial está invadida por masas saltarinas, chiles cohete, cebollas
ninja, batidores locos, frijoles cañón, queso burbujeante y limones eléctricos.
Algunos enemigos disparan proyectiles que puedes esquivar; cada tipo tiene su
propio ritmo de ataque. El Mole Titán aguarda en las salas de jefe. Los enemigos
se fortalecen y aparecen nuevos tipos conforme avanza la partida; el contacto y
los proyectiles permiten un breve periodo de invulnerabilidad tras recibir daño.

Los enemigos dejan chispas de experiencia: recógelas para subir de nivel y
elegir una mejora. La XP necesaria aumenta en cada nivel y los enemigos
resistentes dejan algo menos de experiencia, así las habilidades llegan más
despacio. Las mejoras tienen cuatro rarezas, con colores propios: **rara** azul,
**épica** morada, **legendaria** dorada y **mítica** roja. Las cartas raras son
más comunes que las míticas. Algunas mejoras se combinan en sinergias; cada
tercera oleada incluye un élite. La **Salsa infernal** ofrece más daño y cadencia
a cambio de una vida. Tu disparo apunta automáticamente al enemigo más cercano
cuando te detienes; muévete para esquivar y recoger experiencia.

Cada partida muestra su semilla. Al usar la misma semilla se repiten la generación
de oleadas y las ofertas de mejoras, lo que permite compartir desafíos y comparar
estrategias. El juego sigue iniciándose normalmente con doble clic; la semilla es
opcional:

```sh
python inicio.py --seed 24301
```

También se puede pasar `--seed 24301` al ejecutable.

El perfil local conserva partidas completadas, récords y recetas desbloqueadas.
Se guarda fuera del repositorio (en `%LOCALAPPDATA%\TacoTrouble` en Windows).
Alcanza la oleada 4 para desbloquear **Salsa Furiosa**; derrota a un élite para
desbloquear **Maíz Magnético**. Elige la receta inicial con **A/D** o las flechas
izquierda/derecha en el menú; su bonificación solo afecta a Solo y Cooperativo.

Controles:

- PvE, jugador 1: **WASD** para moverse/esquivar; quédate quieto para disparar.
- PvE cooperativo, jugador 2: **flechas** para moverse/esquivar; quieto dispara.
- Tras despejar una habitación: **camina con WASD o flechas hasta una puerta**
  izquierda, derecha o frente; se abre automáticamente. En un tesoro, **Enter**
  para continuar.
- Versus: jugador 1 usa **WASD + R** y jugador 2 **flechas + P**.
- Menú: **clic**, **flechas** o **W/S** para el modo; **A/D** o flechas
  izquierda/derecha para la receta; **Enter** para jugar y **Esc** para salir.
- En una partida: **Esc** para pausar; desde la pausa puedes continuar, reiniciar
  o volver al menú. **F11** alterna pantalla completa.
- Al recibir una recompensa: **A/D** o **flechas** para elegir y **Enter** para
  continuar.

## Ejecutar desde el código fuente

Descarga el repositorio con **Code → Download ZIP** y extrae la carpeta, o clónalo
con Git. Necesitas Python 3.11 o posterior:

```sh
python -m pip install -r requirements.txt
python inicio.py
```

También se puede iniciar como módulo con `python -m taco_trouble`. Para ejecutar
las pruebas:

```sh
python -m unittest discover -s tests
```

## Organización

- `taco_trouble/app.py`: ciclo principal y gestión de escenas.
- `taco_trouble/scenes/`: menú, partida e interfaz de cada estado.
- `taco_trouble/game/combat/`: creación de pilotos, entidades, arquetipos y
  resolución de combate.
- `taco_trouble/game/progression/`: experiencia, mejoras y recetas.
- `taco_trouble/game/run/`: orquestación del estado de una partida.
- `taco_trouble/game/world/`: habitaciones, rutas y generación de oleadas.
- `taco_trouble/scenes/effects.py`: efectos visuales de las escenas.
- `taco_trouble/profile.py`: progreso local, desbloqueos y guardado atómico.
- `taco_trouble/input.py`: comandos de jugador y controles locales.
- `taco_trouble/network/transport.py`: contrato de transporte para una futura
  capa online; las partidas actuales son locales y no usan UDP.
- `assets/`: arte y audio del juego.

Las versiones publicadas como etiquetas `v*` generan automáticamente un
ejecutable de Windows sin firma digital en GitHub Actions.

## Desarrollo

- [Arquitectura actual y dirección objetivo](ARCHITECTURE.md)
- [Historial de la refactorización](CHANGELOG-REFACTOR.md)
- [Guía de contribución](CONTRIBUTING.md)
