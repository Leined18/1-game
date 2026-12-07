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

En PvE empiezas en la nave: despeja cuatro habitaciones y elige qué puerta abrir.
La ruta de combate tiene más enemigos; la bóveda ofrece un tesoro que cura o
potencia la build. Después despega una travesía espacial con formaciones más
pequeñas, pero más resistentes, y tramos progresivos. La nave está invadida por
masas saltarinas, chiles cohete, cebollas ninja y batidores locos; en el espacio
aparecen tortillas blindadas y manchas de salsa brava. El contacto ya no elimina
enemigos resistentes de un golpe y la tripulación recibe un breve periodo de
invulnerabilidad tras recibir daño.

Los enemigos dejan chispas de experiencia: recógelas para subir de nivel y
elegir una carta de mejora aleatoria. La experiencia necesaria crece más
gradualmente y las recompensas de habitación llegan cada dos salas para que las
habilidades aparezcan con menos frecuencia. Las mejoras crean builds distintas y
algunas se combinan en sinergias; cada tercera oleada incluye un enemigo élite. La
**Salsa infernal** ofrece más daño y cadencia a cambio de una vida. El disparo
apunta automáticamente al enemigo más cercano, así puedes concentrarte en moverte
y recoger experiencia.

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

- PvE, jugador 1: **WASD** para moverse; disparo automático.
- PvE cooperativo, jugador 2: **flechas** para moverse; disparo automático.
- Tras despejar una habitación: **camina con WASD o flechas hasta la puerta**
  izquierda o derecha; en un tesoro, **Enter** para continuar.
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
