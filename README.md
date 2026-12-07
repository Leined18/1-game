# Taco Trouble

Un arcade espacial con sabor a taco: sobrevive oleadas, mejora tu nave y juega
a solas o con alguien en el mismo teclado.

## Descargar y jugar

En Windows, descarga `TacoTrouble.exe` desde
[la última versión publicada](https://github.com/Leined18/1-game/releases/latest)
y ábrelo con doble clic. No necesitas instalar Python ni ejecutar comandos.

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

## Desarrollo

Requiere Python 3.11 o posterior:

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
ejecutable de Windows en GitHub Actions.

### Firma digital de Windows

El flujo de publicación firma el ejecutable con Authenticode antes de crear la
release. Para activarlo, el propietario del repositorio debe obtener un
certificado de firma de código confiable que incluya una clave privada
exportable y guardarlo como PFX. Añade estos secretos en
**Settings → Secrets and variables → Actions**:

- `WINDOWS_CERTIFICATE_BASE64`: el PFX codificado en Base64.
- `WINDOWS_CERTIFICATE_PASSWORD`: la contraseña del PFX.

En PowerShell, copia el PFX en Base64 al portapapeles con:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes(".\publisher.pfx")) | Set-Clipboard
```

No subas el PFX ni su contraseña al repositorio. El flujo falla explícitamente
si faltan los secretos o no puede verificar la firma. La firma identifica al
editor, pero SmartScreen todavía puede mostrar avisos mientras el archivo
construye reputación.
