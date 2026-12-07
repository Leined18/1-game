# Arquitectura de Taco Trouble

**Estado:** refactorización incremental en curso. Este documento describe tanto la
estructura real actual como los límites objetivo; no presenta como terminadas
las etapas pendientes.

## Estructura actual

```text
inicio.py / taco_trouble.__main__
└── taco_trouble.app.GameApp
    ├── taco_trouble.scenes
    │   ├── menu.py
    │   ├── game.py
    │   ├── effects.py
    │   ├── room_art.py
    │   └── room_doors.py
    ├── taco_trouble.game
    │   ├── combat/       # entidades Pygame, arquetipos, colisiones y spawn
    │   ├── progression/  # experiencia, recetas y mejoras
    │   ├── run/          # GameSession y coordinación del run
    │   └── world/        # habitaciones, rutas y oleadas
    ├── servicios en taco_trouble/
    │   ├── assets.py, audio.py, input.py, viewport.py
    │   ├── config.py, modes.py
    │   └── profile.py
    └── network/transport.py  # contrato futuro; no hay transporte UDP
```

`assets/` contiene los recursos del juego. `tests/` contiene pruebas de sesión,
perfil y progresión.

## Flujo y dependencias actuales

```mermaid
flowchart TD
    Entry["inicio.py / __main__.py"] --> App["app.GameApp"]
    App --> Scenes["scenes: menú y partida"]
    Scenes --> Session["game.run.GameSession"]
    Session --> Combat["game.combat"]
    Session --> Progression["game.progression"]
    Session --> World["game.world"]
    App --> Services["assets / audio / input / viewport / profile"]
    Session --> Services
    Scenes --> Drawing["ui.py, room_art.py, room_doors.py y effects.py"]
    Network["network.InputTransport"] -. "sin consumidor aún" .-> Services
```

La navegación entre escenas pasa por `GameApp`. La sesión ya delega la
resolución de colisiones, el cálculo de experiencia, la creación inicial de
jugadores y las reglas de recompensas de tesoro. Los subpaquetes `combat`,
`progression`, `run` y `world` exponen sus APIs mediante `__init__.py`.
La representación de las puertas de la nave vive en `scenes/room_doors.py`;
`GameSession` controla su apertura temporizada, selección aleatoria y cambio de
habitación. Los proyectiles enemigos se resuelven como un sistema PvE separado
de los disparos de los jugadores.

## Límites aún pendientes

- `GameSession` todavía coordina estado, oleadas, puertas, tesoros, recompensas
  y modos; además depende de sprites y grupos de Pygame.
- `GameScene` combina input de escena, registro de resultados y dibujo de HUD,
  pausa y pantallas de recompensa; las puertas y el arte de habitaciones ya
  tienen módulos de presentación separados.
- Los catálogos de enemigos, mejoras, recetas y habitaciones siguen definidos
  en Python. En particular, los datos de arquetipos y su dibujo conviven en
  `game/combat/enemies.py`; los pesos de rareza están en `progression/upgrades.py`.
- `profile.py` utiliza el catálogo de recetas de `game/progression`.
- Los servicios de plataforma y configuración siguen en el nivel raíz del
  paquete; todavía no hay paquetes `core/`, `platform/` ni `shared/`.
- La interfaz `network/transport.py` no implementa ni activa multijugador online.
- La semilla controla la generación de gameplay; los efectos de partículas aún
  usan su propio generador no inyectado.

## Deuda técnica priorizada

1. **Alta — `GameSession` sigue siendo coordinador y runtime Pygame.** Extraer
   transiciones de mundo y reducir dependencias directas de sprites, grupos y
   servicios.
2. **Alta — `GameScene` mezcla presentación, input y ciclo de partida.** Separar
   HUD/overlays y mantener la escena como adaptador de interacción.
3. **Media — contenido hardcodeado en módulos Python.** Separar catálogos de
   reglas, validar sus esquemas y comprobar que el ejecutable incluya esos datos.
4. **Media — infraestructura y perfil aún en el nivel raíz.** Agrupar
   composición, adaptadores y persistencia sin romper los puntos de entrada.
5. **Baja — cobertura visual y aleatoriedad cosmética.** CI ejecuta tests, pero
   no sustituye la validación visual; las partículas aún usan su propio
   generador aleatorio, independiente de la semilla del run.

## Dirección objetivo

```mermaid
flowchart TD
    UI["UI: escenas, input visual y presentación"] --> Core["Core: ciclo y contratos"]
    Platform["Adaptadores Pygame, audio, archivos"] --> Core
    Core --> Features["Features: run, combate, mundo, progresión, perfil"]
    Features --> Shared["Shared: tipos y reglas puras"]
    Data["Catálogos validados"] --> Features
```

La dirección de dependencias deseada es hacia contratos estables y reglas puras:
las features no deberían importar renderizado ni persistencia. Los catálogos
deben aportar parámetros y descripciones; los efectos ejecutables de las
mejoras permanecen en código. Cada paquete Python mantiene su API pública en
`__init__.py`.

## Decisiones de migración

1. Migrar en cambios pequeños y mantener el comportamiento observable.
2. Conservar `inicio.py` y `python -m taco_trouble` como puntos de entrada.
3. No añadir dependencias para mover datos o módulos; usar biblioteca estándar
   y herramientas ya presentes.
4. Probar reglas puras sin iniciar Pygame; mantener pruebas de integración para
   transiciones y comportamiento entre sistemas.
5. No implementar UDP como parte de una reorganización arquitectónica.

## Siguientes etapas

1. Terminar de separar responsabilidades de `GameSession`.
2. Extraer presentación e input de `GameScene`.
3. Separar y validar catálogos de contenido; ajustar el empaquetado para incluirlos.
4. Agrupar ciclo/composición y adaptadores de plataforma en paquetes explícitos.
5. Mantener los documentos sincronizados y ampliar pruebas de presentación a
   medida que se separen sus responsabilidades.
