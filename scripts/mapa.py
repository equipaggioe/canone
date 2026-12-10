"""Escribe el estilo oscuro de la plantilla del servidor desde el dark de OpenFreeMap de fuentes/.

    python scripts/mapa.py
"""

from verificar import MAPA, estilo_oscuro


def main() -> None:
    MAPA.write_text(estilo_oscuro(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
