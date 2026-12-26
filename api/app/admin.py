"""Da o quita el permiso de administrador: python -m app.admin dar correo@ejemplo.com"""

import argparse
from contextlib import closing

from .datos import conectar, preparar


def main() -> None:
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument("accion", choices=["dar", "quitar"])
    opciones.add_argument("correo")
    pedido = opciones.parse_args()
    preparar()
    with closing(conectar()) as base, base:
        cambio = base.execute(
            "UPDATE cuentas SET admin = ? WHERE correo = ?", (pedido.accion == "dar", pedido.correo.lower())
        )
    print("Listo." if cambio.rowcount else "No hay una cuenta con ese correo.")


if __name__ == "__main__":
    main()
