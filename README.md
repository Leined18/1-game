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

- **Solo:** campaña roguelite PvE, oleadas progresivas y mejoras entre rondas.
- **Cooperativo local:** dos pilotos luchan juntos contra enemigos y comparten
  las mejoras que eligen entre oleadas.
- **Versus local:** combate de dos jugadores, cada uno con su lado de la arena y
  tres vidas.

Controles:

- Jugador 1: **WASD** para moverse y **R** para disparar.
- Jugador 2: **flechas** para moverse y **P** para disparar.
- Menú: **flechas** o **W/S**, **Enter** para elegir y **Esc** para volver o salir.
- En una partida: **Esc** para regresar al menú y **F11** para pantalla completa.
- Entre oleadas: **A/D** o **flechas** para elegir una mejora y **Enter** para seguir.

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
- `taco_trouble/game/`: entidades, sesiones, oleadas y mejoras.
- `taco_trouble/input.py`: comandos de jugador y controles locales.
- `taco_trouble/network/transport.py`: contrato de transporte para una futura
  capa online; las partidas actuales son locales y no usan UDP.
- `assets/`: arte y audio del juego.

Las versiones publicadas como etiquetas `v*` generan automáticamente un
ejecutable de Windows sin firma digital en GitHub Actions.
