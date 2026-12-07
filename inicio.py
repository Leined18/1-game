import argparse

from taco_trouble.app import main


def _seed_argument(value: str) -> int:
    try:
        seed = int(value, 10)
    except ValueError:
        try:
            seed = int(value, 0)
        except ValueError as error:
            raise argparse.ArgumentTypeError("la semilla debe ser un entero") from error
    if not 0 <= seed <= 0xFFFFFFFF:
        raise argparse.ArgumentTypeError("la semilla debe estar entre 0 y 4294967295")
    return seed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inicia Taco Trouble.")
    parser.add_argument(
        "--seed",
        type=_seed_argument,
        help="repite una partida con una semilla específica (entero de 32 bits)",
    )
    arguments = parser.parse_args()
    main(seed=arguments.seed)

