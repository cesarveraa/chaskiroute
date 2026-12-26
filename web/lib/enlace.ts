import type { Punto } from "./api";

const escribir = (punto: Punto) => punto.map((n) => n.toFixed(5)).join(",");

/** Parámetros con los que se comparte un viaje. */
export function parametrosViaje(desde: Punto | null, hasta: Punto | null): string {
  const partes = [desde && `desde=${escribir(desde)}`, hasta && `hasta=${escribir(hasta)}`].filter(Boolean);
  return partes.length ? `?${partes.join("&")}` : "";
}

export const enlaceViaje = (desde: Punto | null, hasta: Punto | null) => `/viaje/${parametrosViaje(desde, hasta)}`;

export function leerPunto(texto: string | null): Punto | null {
  const [lat, lng, ...resto] = (texto ?? "").split(",").map(Number);
  const valido = resto.length === 0 && Math.abs(lat) <= 90 && Math.abs(lng) <= 180;
  return valido ? [lat, lng] : null;
}
