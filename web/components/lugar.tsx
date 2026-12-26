"use client";

import { useEffect, useId, useState } from "react";
import { type Lugar as Hallado, type Punto, buscarLugares, lugarCerca } from "@/lib/api";

export type Extremo = "origen" | "destino";

interface Props {
  extremo: Extremo;
  punto: Punto | null;
  activo: boolean;
  alActivar: () => void;
  alElegir: (punto: Punto) => void;
}

/** Campo para escribir un lugar. Si se marcó en el mapa, muestra el nombre más cercano. */
export function Lugar({ extremo, punto, activo, alActivar, alElegir }: Props) {
  const lista = useId();
  const [texto, setTexto] = useState("");
  const [escribiendo, setEscribiendo] = useState(false);
  const [hallados, setHallados] = useState<Hallado[] | null>(null);
  const [marcado, setMarcado] = useState(-1);
  const busqueda = escribiendo ? texto.trim() : "";

  useEffect(() => {
    setEscribiendo(false);
    if (!punto) return setTexto("");
    const control = new AbortController();
    setTexto("Marcado en el mapa");
    lugarCerca(punto, control.signal).then((lugar) => lugar && setTexto(lugar.nombre), () => {});
    return () => control.abort();
  }, [punto]);

  useEffect(() => {
    setHallados(null);
    setMarcado(-1);
    if (busqueda.length < 2) return;
    const control = new AbortController();
    const espera = setTimeout(() => buscarLugares(busqueda, control.signal).then(setHallados, () => {}), 200);
    return () => {
      clearTimeout(espera);
      control.abort();
    };
  }, [busqueda]);

  const elegir = (lugar: Hallado) => {
    setEscribiendo(false);
    alElegir([lugar.lat, lugar.lng]);
  };

  const teclas = (evento: React.KeyboardEvent) => {
    if (evento.key === "Escape") setEscribiendo(false);
    if (!hallados?.length) return;
    if (evento.key === "Enter") elegir(hallados[Math.max(0, marcado)]);
    if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      setMarcado((m) => (m + (evento.key === "ArrowDown" ? 1 : hallados.length - 1 + Number(m < 0))) % hallados.length);
    }
  };

  return (
    <div className="relative">
      <label
        className={`flex min-h-12 items-center gap-3 rounded-lg border-2 bg-white px-3 text-sm focus-within:ring-2 focus-within:ring-marca-azul/40 ${
          activo ? "border-marca-azul" : "border-slate-200"
        }`}
      >
        <span
          className={`grid size-6 shrink-0 place-items-center rounded-full text-xs font-bold text-white ${
            extremo === "origen" ? "bg-green-700" : "bg-red-700"
          }`}
        >
          {extremo === "origen" ? "A" : "B"}
        </span>
        <span className="min-w-0 flex-1 py-1">
          <span className="block font-medium capitalize">{extremo}</span>
          <input
            role="combobox"
            aria-expanded={hallados !== null}
            aria-controls={lista}
            aria-activedescendant={marcado >= 0 ? `${lista}-${marcado}` : undefined}
            aria-autocomplete="list"
            autoComplete="off"
            placeholder="Plaza, zona, avenida…"
            value={texto}
            onFocus={(e) => {
              alActivar();
              e.target.select();
            }}
            onChange={(e) => {
              setTexto(e.target.value);
              setEscribiendo(true);
            }}
            onKeyDown={teclas}
            onBlur={() => setEscribiendo(false)}
            className="w-full bg-transparent text-base text-slate-700 !outline-none placeholder:text-slate-500"
          />
        </span>
      </label>
      {hallados && (
        <ul
          id={lista}
          role="listbox"
          aria-label={`Lugares para el ${extremo}`}
          className="absolute inset-x-0 z-10 mt-1 max-h-72 overflow-y-auto rounded-lg border-2 border-slate-200 bg-white py-1 shadow-lg"
        >
          {hallados.length === 0 && <li role="option" aria-selected={false} aria-disabled className="px-3 py-2 text-sm text-slate-600">Sin resultados. Márcalo en el mapa.</li>}
          {hallados.map((lugar, i) => (
            <li
              key={i}
              id={`${lista}-${i}`}
              role="option"
              aria-selected={i === marcado}
              onMouseDown={(e) => {
                e.preventDefault();
                elegir(lugar);
              }}
              className={`cursor-pointer px-3 py-2.5 text-sm hover:bg-slate-100 ${i === marcado ? "bg-slate-100" : ""}`}
            >
              <span className="block font-medium">{lugar.nombre}</span>
              <span className="text-slate-600 first-letter:uppercase">{lugar.tipo}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
