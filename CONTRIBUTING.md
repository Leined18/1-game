# Guía de contribución

## Preparar y validar

Requiere Python 3.11 o posterior:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Antes de enviar un cambio, ejecuta la suite completa. Para cambios de reglas,
añade pruebas enfocadas en el paquete correspondiente; reserva las pruebas de
integración para transiciones entre sistemas.

## Dónde añadir código

- **Combate y entidades:** `taco_trouble/game/combat/`
- **Experiencia, recetas y mejoras:** `taco_trouble/game/progression/`
- **Estado y orquestación del run:** `taco_trouble/game/run/`
- **Habitaciones, rutas y oleadas:** `taco_trouble/game/world/`
- **Escenas y efectos visuales:** `taco_trouble/scenes/`
- **Persistencia del perfil:** `taco_trouble/profile.py`

Mantén la lógica cerca de su dominio. Expón símbolos de un paquete solo cuando
sean parte de su API pública; actualiza su `__init__.py` y las pruebas si haces
ese cambio.

## Añadir contenido

- Para un enemigo, define sus estadísticas y arquetipo en
  `game/combat/enemies.py`; los motivos visuales actuales también se dibujan
  allí. Añade o adapta una prueba de generación/combate.
- Para una mejora, registra sus requisitos y efecto en
  `game/progression/upgrades.py`; cubre rangos, requisitos y cambios aplicados.
- Para una receta, actualiza `game/progression/recipes.py` y el comportamiento
  de desbloqueo del perfil si corresponde.
- Para una habitación, añade sus datos en `game/world/definitions.py` y prueba
  la selección de rutas si cambia la generación.

Los catálogos todavía viven en Python; no simules que son datos externos ni
añadas un nuevo formato sin incluir su validación y empaquetado.

## Reglas de diseño

1. Evita añadir ramas de contenido a `GameApp`; debe seguir siendo el punto de
   composición y ciclo de aplicación.
2. Prefiere funciones puras para reglas de balance y pasa el RNG cuando una
   decisión aleatoria afecte al gameplay.
3. No importes escenas desde módulos de dominio. Mantén las dependencias en una
   sola dirección.
4. Conserva controles, balance y apariencia salvo que el cambio los solicite.
5. No añadas dependencias sin justificarlo y pedir autorización.
6. Documenta cualquier nueva frontera o decisión que afecte a cómo se extiende
   el juego.
