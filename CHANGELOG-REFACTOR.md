# Changelog de refactorización

La refactorización está **en curso**. Esta lista registra cambios de estructura,
no una nueva versión de juego. Los cambios de gameplay y presentación se
registran aparte para distinguirlos de la reorganización interna.

## Ajustes de gameplay y presentación

- En PvE el disparo automático se activa al quedarse quieto; moverse permite
  esquivar sin disparar. Versus conserva sus controles.
- Las puertas de la nave están visibles durante el nivel. Tras despejar una
  habitación, muestran el riesgo y la recompensa de cada ruta; acercarse inicia
  una apertura animada antes de entrar.
- La presentación de puertas se separó en `scenes/room_doors.py`. Los valores
  de combate y tesoro existentes se conservan; solo se aclararon sus textos.
- Se añadieron tres accesos y cinco destinos de ruta seleccionados al azar:
  combate, jefe, mejora, elección de tres mejoras y tesoro.
- Algunos enemigos disparan proyectiles dirigidos; se añadieron proyectiles
  visibles, colisiones PvE y el jefe Mole Titán.
- Se añadieron nuevos enemigos de cocina y fuerza escalada por oleada. Subir de
  nivel requiere más XP y los enemigos resistentes dan algo menos.
- Las mejoras ahora tienen rarezas ponderadas (rara, épica, legendaria y mítica)
  con colores diferenciados en las cartas.

## 2026-12-07

### Completado

- Se centralizó la navegación entre menú y partida en `GameApp`, eliminando la
  dependencia recíproca entre las escenas.
- Se extrajo el cálculo de umbrales de experiencia a
  `game/progression/experience.py`, manteniendo el acceso usado por la sesión y
  la interfaz.
- Se extrajo la resolución de colisiones y proyectiles a
  `game/combat/resolver.py`; puntuación, audio y XP siguen coordinados por la
  sesión.
- Se agrupó el gameplay por dominios: `combat/`, `progression/`, `run/` y
  `world/`, con APIs de paquete en sus `__init__.py`.
- Se movió la creación inicial de jugadores a `game/combat/spawning.py` y los
  efectos visuales de partículas a `scenes/effects.py`.
- Se extrajeron las reglas de recompensas de tesoro a `game/run/treasure.py`;
  `GameSession` conserva la coordinación del estado, puntuación y mensaje.
- Se actualizaron imports, README y pruebas para reflejar las nuevas rutas.
- Se añadió CI para ejecutar tests en pushes/PRs y antes de empaquetar un release.

### Movimientos y divisiones

- `game/entities.py`, `game/enemies.py` y el resolvedor de combate se agruparon
  bajo `game/combat/`; la construcción de pilotos quedó en `spawning.py`.
- Experiencia, recetas y mejoras se agruparon bajo `game/progression/`.
- Las recompensas de tesoro ahora se resuelven desde `game/run/treasure.py`,
  con pruebas aisladas para reparación, plasma y magnetismo.
- `game/session.py` pasó a `game/run/session.py`; `game/world.py` y
  `game/waves.py` pasaron a `game/world/`.
- `game/effects.py` pasó a `scenes/effects.py` porque solo representa efectos
  visuales.
- No se eliminó lógica de gameplay deliberadamente; se movió o delegó en módulos
  especializados. No se añadieron dependencias.

### Validación

- `python -m unittest discover -s tests -v`: **38 tests OK**.
- Las recompensas de tesoro tienen pruebas deterministas aisladas de Pygame.
- Pylance no reportó diagnósticos en los módulos revisados tras los cambios de
  paquetes.
- Ambos workflows usan Python 3.11, igual que el entorno de build del ejecutable.

### Pendiente

- `GameSession` aún coordina varias áreas del run y depende de Pygame.
- `GameScene` todavía combina presentación, input y coordinación.
- Los catálogos de contenido siguen en Python; falta su validación como datos.
- La reorganización de `core`, servicios de plataforma, perfil y UI aún no está
  terminada.
