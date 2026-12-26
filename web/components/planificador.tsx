"use client";

import { ArrowDownUp } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { type Modo, type Punto, type Viaje, Tope, buscarViajes, contarLineas } from "@/lib/api";
import { leerPunto, parametrosViaje } from "@/lib/enlace";
import { MODOS } from "@/lib/transporte";
import { type Extremo, Lugar } from "./lugar";
import { Marca } from "./marca";
import { Opcion } from "./opcion";

const Mapa = dynamic(() => import("./mapa"), { ssr: false });

type Estado = "inicio" | "buscando" | "listo" | "error";
const TODOS = Object.keys(MODOS) as Modo[];

export function Planificador() {
  const [puntos, setPuntos] = useState<Record<Extremo, Punto | null>>({ origen: null, destino: null });
  const [eligiendo, setEligiendo] = useState<Extremo>("origen");
  const [modos, setModos] = useState<Modo[]>(TODOS);
  const [cargadas, setCargadas] = useState<Partial<Record<Modo, number>> | null>(null);
  const [viajes, setViajes] = useState<Viaje[]>([]);
  const [elegido, setElegido] = useState(0);
  const [estado, setEstado] = useState<Estado>("inicio");
  const [tope, setTope] = useState("");
  const { origen, destino } = puntos;

  // El viaje va en la dirección de la página para poder compartirlo.
  useEffect(() => {
    const parametros = new URLSearchParams(window.location.search);
    const desde = leerPunto(parametros.get("desde"));
    const hasta = leerPunto(parametros.get("hasta"));
    setPuntos({ origen: desde, destino: hasta });
    if (desde) setEligiendo("destino");

    const control = new AbortController();
    contarLineas(control.signal).then(setCargadas, () => {});
    return () => control.abort();
  }, []);

  useEffect(() => {
    if (!origen || !destino || modos.length === 0) {
      setViajes([]);
      setEstado("inicio");
      return;
    }
    window.history.replaceState(null, "", parametrosViaje(origen, destino));
    const control = new AbortController();
    setEstado("buscando");
    buscarViajes(origen, destino, modos, control.signal).then(
      (encontrados) => {
        setViajes(encontrados);
        setElegido(0);
        setEstado("listo");
      },
      (error) => {
        if (control.signal.aborted) return;
        setTope(error instanceof Tope ? error.message : "");
        setViajes([]);
        setEstado("error");
      },
    );
    return () => control.abort();
  }, [origen, destino, modos]);

  const alTocar = useCallback(
    (punto: Punto) => {
      setPuntos((previos) => ({ ...previos, [eligiendo]: punto }));
      setEligiendo(eligiendo === "origen" ? "destino" : "origen");
    },
    [eligiendo],
  );

  const mensaje = {
    inicio: modos.length === 0 ? "Elige al menos un transporte." : `Escribe el ${eligiendo} o tócalo en el mapa.`,
    buscando: "Buscando opciones…",
    listo: viajes.length === 0 ? "No encontramos un viaje entre esos puntos. Prueba con otros más cerca de una avenida." : "",
    error: tope || "No pudimos consultar las rutas. Prueba de nuevo en un momento.",
  }[estado];

  return (
    <div className="flex min-h-dvh flex-col md:h-dvh md:flex-row">
      <main className="order-2 flex flex-col gap-5 p-5 md:order-1 md:w-[25rem] md:overflow-y-auto">
        <header>
          <Link href="/" className="flex items-center gap-3 rounded-lg" aria-label="ChaskiRoute, volver al inicio">
            <Marca />
            <div>
              <h1 className="text-xl font-bold">ChaskiRoute</h1>
              <p className="text-sm text-slate-600">Cómo llegar por La Paz y El Alto</p>
            </div>
          </Link>
        </header>

        <section aria-label="Origen y destino" className="flex items-stretch gap-2">
          <div className="flex-1 space-y-2">
            {(["origen", "destino"] as const).map((extremo) => (
              <Lugar
                key={extremo}
                extremo={extremo}
                punto={puntos[extremo]}
                activo={eligiendo === extremo}
                alActivar={() => setEligiendo(extremo)}
                alElegir={(punto) => {
                  setPuntos((previos) => ({ ...previos, [extremo]: punto }));
                  setEligiendo(extremo === "origen" ? "destino" : "origen");
                }}
              />
            ))}
          </div>
          <button
            type="button"
            aria-label="Invertir origen y destino"
            onClick={() => setPuntos({ origen: destino, destino: origen })}
            className="grid w-12 cursor-pointer place-items-center rounded-lg border-2 border-slate-200 bg-white"
          >
            <ArrowDownUp aria-hidden className="size-5" />
          </button>
        </section>

        <fieldset>
          <legend className="mb-2 text-sm font-medium">Transporte</legend>
          <div className="flex flex-wrap gap-2">
            {TODOS.map((modo) => {
              const sinDatos = cargadas !== null && !cargadas[modo];
              return (
                <label
                  key={modo}
                  className={`flex min-h-11 items-center gap-2 rounded-lg border-2 border-slate-200 bg-white px-3 text-sm ${
                    sinDatos ? "text-slate-500" : "cursor-pointer"
                  }`}
                >
                  <input
                    type="checkbox"
                    disabled={sinDatos}
                    checked={!sinDatos && modos.includes(modo)}
                    onChange={() =>
                      setModos((m) => (m.includes(modo) ? m.filter((x) => x !== modo) : [...m, modo]))
                    }
                  />
                  {MODOS[modo].nombre}
                  {sinDatos && " (sin datos)"}
                </label>
              );
            })}
          </div>
        </fieldset>

        <section aria-label="Opciones de viaje" className="space-y-3">
          <p role="status" className="text-sm text-slate-700 empty:hidden">
            {mensaje}
          </p>
          <ul className="space-y-3">
            {viajes.map((viaje, i) => (
              <Opcion key={i} viaje={viaje} elegida={i === elegido} alElegir={() => setElegido(i)} />
            ))}
          </ul>
        </section>

        <p className="mt-auto text-xs text-slate-600">
          Faltan líneas por cargar y los recorridos pueden estar desactualizados. Los tiempos, precios y emisiones son estimados.
        </p>
      </main>
      <div className="order-1 h-[45dvh] md:order-2 md:h-full md:flex-1">
        <Mapa origen={origen} destino={destino} viaje={viajes[elegido] ?? null} alTocar={alTocar} />
      </div>
    </div>
  );
}
