import { Bus, CableCar, Footprints } from "lucide-react";
import type { Tramo, Viaje } from "@/lib/api";
import { MODOS, colorDe, metros } from "@/lib/transporte";

function Icono({ tipo }: { tipo: Tramo["tipo"] }) {
  const Dibujo = tipo === "caminata" ? Footprints : tipo === "teleferico" ? CableCar : Bus;
  return <Dibujo aria-hidden className="size-4 shrink-0" />;
}

function Paso({ tramo }: { tramo: Tramo }) {
  const texto =
    tramo.tipo === "caminata"
      ? `Camina ${metros(tramo.distancia_m)}`
      : `${MODOS[tramo.tipo].nombre} ${tramo.linea} · ${metros(tramo.distancia_m)}`;
  return (
    <li className="flex gap-3">
      <span
        className="grid size-7 shrink-0 place-items-center rounded-full text-white"
        style={{ background: colorDe(tramo) }}
      >
        <Icono tipo={tramo.tipo} />
      </span>
      <span className="text-sm">
        <span className="block font-medium">{texto}</span>
        <span className="text-slate-600">
          {Math.max(1, tramo.duracion_min)} min
          {tramo.espera_min > 0 && ` y unos ${tramo.espera_min} de espera`}
        </span>
      </span>
    </li>
  );
}

interface Props {
  viaje: Viaje;
  elegida: boolean;
  alElegir: () => void;
}

export function Opcion({ viaje, elegida, alElegir }: Props) {
  const lineas = viaje.tramos.filter((t) => t.tipo !== "caminata");
  const cambios =
    viaje.transbordos === 0 ? "Sin transbordos" : `${viaje.transbordos} transbordo${viaje.transbordos > 1 ? "s" : ""}`;

  return (
    <li className={`rounded-xl border-2 bg-white ${elegida ? "border-marca-azul" : "border-slate-200"}`}>
      <button type="button" aria-expanded={elegida} onClick={alElegir} className="w-full cursor-pointer p-4 text-left">
        <span className="flex items-baseline justify-between gap-3">
          <span className="text-2xl font-bold">≈ {viaje.duracion_min} min</span>
          <span className="text-sm text-slate-600">{lineas.length > 0 ? cambios : "Solo a pie"}</span>
        </span>
        <span className="mt-2 flex flex-wrap items-center gap-1.5">
          {lineas.map((tramo, i) => (
            <span
              key={i}
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-sm font-semibold text-white"
              style={{ background: colorDe(tramo) }}
            >
              <Icono tipo={tramo.tipo} />
              {tramo.linea}
            </span>
          ))}
          <span className="text-sm text-slate-600">{metros(viaje.caminata_m)} a pie</span>
        </span>
      </button>
      {elegida && (
        <ol className="space-y-3 border-t border-slate-200 p-4">
          {viaje.tramos.map((tramo, i) => (
            <Paso key={i} tramo={tramo} />
          ))}
        </ol>
      )}
    </li>
  );
}
