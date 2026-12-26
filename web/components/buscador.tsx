"use client";

import { MapPin, Search } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Punto } from "@/lib/api";
import { enlaceViaje } from "@/lib/enlace";
import { type Extremo, Lugar } from "./lugar";

/** Búsqueda rápida de la portada: abre el planificador con el viaje ya puesto. */
export function Buscador() {
  const router = useRouter();
  const [puntos, setPuntos] = useState<Record<Extremo, Punto | null>>({ origen: null, destino: null });
  const [activo, setActivo] = useState<Extremo | null>(null);
  const enlace = enlaceViaje(puntos.origen, puntos.destino);
  const falta = !puntos.origen ? "origen" : !puntos.destino ? "destino" : null;

  return (
    <>
      <div className="flex flex-col gap-4 md:flex-row md:items-stretch">
        {(["origen", "destino"] as const).map((extremo) => (
          <div key={extremo} className="md:flex-1">
            <Lugar
              extremo={extremo}
              punto={puntos[extremo]}
              activo={activo === extremo}
              alActivar={() => setActivo(extremo)}
              alElegir={(punto) => setPuntos((previos) => ({ ...previos, [extremo]: punto }))}
            />
          </div>
        ))}
        <button
          type="button"
          disabled={falta !== null}
          onClick={() => router.push(enlace)}
          className="flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-marca-azul to-marca-verde px-8 font-semibold text-white hover:brightness-110 disabled:cursor-default disabled:opacity-60 disabled:hover:brightness-100"
        >
          <Search aria-hidden className="size-5" />
          Buscar ruta
        </button>
      </div>
      <div className="mt-5 flex flex-wrap items-center justify-center gap-x-4 gap-y-2">
        <Link
          href={enlace}
          className="flex min-h-11 items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 text-sm font-medium hover:bg-slate-50"
        >
          <MapPin aria-hidden className="size-4" />
          Elegir en el mapa
        </Link>
        <p role="status" className="text-sm text-slate-600">
          {falta ? `Escribe el ${falta} y elígelo de la lista.` : "Listo para buscar."}
        </p>
      </div>
    </>
  );
}
