"use client";

import L from "leaflet";
import { useEffect, useRef } from "react";
import type { Punto, Viaje } from "@/lib/api";
import { colorDe } from "@/lib/transporte";

interface Props {
  origen: Punto | null;
  destino: Punto | null;
  viaje: Viaje | null;
  alTocar: (punto: Punto) => void;
}

const LA_PAZ: Punto = [-16.51, -68.125];

function marcador(letra: string, color: string) {
  return L.divIcon({
    className: "",
    html: `<div style="background:${color};color:#fff;width:28px;height:28px;border-radius:50%;border:3px solid #fff;display:grid;place-items:center;font:700 13px system-ui;box-shadow:0 1px 4px #0006">${letra}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

export default function Mapa({ origen, destino, viaje, alTocar }: Props) {
  const contenedor = useRef<HTMLDivElement>(null);
  const mapa = useRef<L.Map | null>(null);
  const capa = useRef<L.LayerGroup | null>(null);
  const tocar = useRef(alTocar);

  useEffect(() => {
    tocar.current = alTocar;
  }, [alTocar]);

  useEffect(() => {
    if (!contenedor.current) return;
    const nuevo = L.map(contenedor.current).setView(LA_PAZ, 13);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; colaboradores de OpenStreetMap",
    }).addTo(nuevo);
    nuevo.on("click", ({ latlng }) => tocar.current([latlng.lat, latlng.lng]));
    capa.current = L.layerGroup().addTo(nuevo);
    mapa.current = nuevo;
    return () => {
      nuevo.remove();
      mapa.current = null;
    };
  }, []);

  useEffect(() => {
    if (!mapa.current || !capa.current) return;
    const dibujo = capa.current.clearLayers();
    for (const tramo of viaje?.tramos ?? []) {
      const aPie = tramo.tipo === "caminata";
      if (!aPie) L.polyline(tramo.trazo, { color: "#fff", weight: 9 }).addTo(dibujo);
      L.polyline(tramo.trazo, {
        color: colorDe(tramo),
        weight: aPie ? 4 : 6,
        dashArray: aPie ? "2 8" : undefined,
      }).addTo(dibujo);
    }
    if (origen) L.marker(origen, { icon: marcador("A", "#15803d"), title: "Origen" }).addTo(dibujo);
    if (destino) L.marker(destino, { icon: marcador("B", "#b91c1c"), title: "Destino" }).addTo(dibujo);
    if (viaje) {
      mapa.current.fitBounds(L.latLngBounds(viaje.tramos.flatMap((t) => t.trazo)), { padding: [40, 40] });
    }
  }, [origen, destino, viaje]);

  return (
    <div
      ref={contenedor}
      role="application"
      aria-label="Mapa para elegir el origen y el destino"
      className="z-0 h-full w-full"
    />
  );
}
