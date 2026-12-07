# Taco Trouble

## Descargar y jugar en Windows

Descarga `TacoTrouble.exe` desde [la última versión publicada](https://github.com/Leined18/1-game/releases/latest) y ábrelo con doble clic. No necesitas instalar Python ni ejecutar comandos.

El ejecutable se genera y se adjunta automáticamente al publicar una versión con una etiqueta que empiece por `v` (por ejemplo, `v1.0.0`).

## Requisitos Generales

### Python
- **Linux**: Python 3 y `pip` ya deberían estar preinstalados en la mayoría de las distribuciones. Si no es así, se pueden instalar fácilmente.
- **Windows**: Python 3 debe ser instalado y configurado en el PATH.

### Pygame
- Pygame es una biblioteca esencial para el juego. Se instalará usando `pip`.

---


```bash
sudo apt update
sudo apt install python3 python3-pip -y
sudo apt install python3-pygame

```


## Linux

```
git clone git@github.com:Leined18/1-game.git && cd 1-game && python3 inicio.py
```

## Windows

```
git clone https://github.com/Leined18/1-game.git; cd 1-game; python inicio.py
```

## Controles

### Primer jugador:
- Moverse: LEFT, UP, RIGHT, DOWN (← ↑ → ↓)
- Disparar: P
### Segundo jugador:
- Moverse: W, A, S, D
- Disparar: R
