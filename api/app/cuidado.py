"""Cuidado de los recorridos: alcanza para viajar todo el día, pero no para copiar la red.

Cada persona tiene su tope: con cuenta va por la cuenta y sin cuenta por su red. Además hay un
tope por red para todos juntos, para que crear muchas cuentas no sirva de nada.
"""

import os
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from .cuentas import Quiza
from .limite import DIA, MINUTO, Limite, LimiteDistintos, origen, registro

ESPERA = "Hiciste muchas búsquedas seguidas. Espera un minuto y vuelve a probar."
MAÑANA = "Llegaste al máximo de búsquedas por hoy. Vuelve a probar mañana."

# Ayi compara cinco formas de llegar en cada búsqueda.
por_minuto = Limite(60, MINUTO, ESPERA)
por_dia = Limite(500, DIA, MAÑANA)
red_por_minuto = Limite(240, MINUTO, ESPERA)
red_por_dia = Limite(3_000, DIA, MAÑANA)

# Líneas distintas por día. Solo con recorridos privados.
LINEAS = int(os.getenv("CHASKI_LINEAS_POR_DIA") or 100)
lineas_sin_cuenta = LimiteDistintos(LINEAS, DIA, MAÑANA)
lineas_con_cuenta = LimiteDistintos(LINEAS * 3 // 2, DIA, MAÑANA)
lineas_por_red = LimiteDistintos(LINEAS * 5 // 2, DIA, MAÑANA)
TODOS = (
    por_minuto, por_dia, red_por_minuto, red_por_dia,
    lineas_sin_cuenta, lineas_con_cuenta, lineas_por_red,
)


class Visita:
    def __init__(self, pedido: Request, cuenta: Quiza):
        self.red = origen(pedido)
        self.con_cuenta = cuenta is not None
        self.quien = f"cuenta {cuenta.id}" if cuenta else self.red
        self._con_aviso(self._contar_busqueda)

    def ver_lineas(self, lineas: set[str]) -> None:
        self._con_aviso(lambda: self._contar_lineas(lineas))

    def _contar_busqueda(self) -> None:
        for limite, quien in (
            (por_minuto, self.quien),
            (por_dia, self.quien),
            (red_por_minuto, self.red),
            (red_por_dia, self.red),
        ):
            limite.usar(quien)

    def _contar_lineas(self, lineas: set[str]) -> None:
        (lineas_con_cuenta if self.con_cuenta else lineas_sin_cuenta).ver(self.quien, lineas)
        lineas_por_red.ver(self.red, lineas)

    def _con_aviso(self, contar) -> None:
        try:
            contar()
        except HTTPException as freno:
            registro.warning("Tope alcanzado: %s desde %s. %s", self.quien, self.red, freno.detail)
            raise


VisitaActual = Annotated[Visita, Depends()]
