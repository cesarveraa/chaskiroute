const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Punto = [lat: number, lng: number];
export type Modo = "minibus" | "pumakatari" | "teleferico";

export interface Tramo {
  tipo: Modo | "caminata";
  linea: string | null;
  sentido: string | null;
  tambien: string[];
  distancia_m: number;
  duracion_min: number;
  espera_min: number;
  trazo: Punto[];
}

export interface Viaje {
  duracion_min: number;
  transbordos: number;
  caminata_m: number;
  precio_bs: number;
  co2_kg: number;
  tramos: Tramo[];
}

/** El servidor pide esperar. El mensaje es para mostrarlo tal cual. */
export class Tope extends Error {}

export async function buscarViajes(
  origen: Punto,
  destino: Punto,
  modos: Modo[],
  signal: AbortSignal,
): Promise<Viaje[]> {
  const respuesta = await fetch(`${API_URL}/viajes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ origen, destino, modos, max_caminata_m: 800 }),
    signal,
  });
  if (respuesta.status === 404) return [];
  if (respuesta.status === 429) throw new Tope((await respuesta.json()).detail);
  if (!respuesta.ok) throw new Error(`La API respondió ${respuesta.status}`);
  return respuesta.json();
}

export interface Lugar {
  nombre: string;
  tipo: string;
  lat: number;
  lng: number;
}

async function pedir<T>(ruta: string, signal: AbortSignal): Promise<T> {
  const respuesta = await fetch(`${API_URL}${ruta}`, { signal });
  if (!respuesta.ok) throw new Error(`La API respondió ${respuesta.status}`);
  return respuesta.json();
}

export const buscarLugares = (texto: string, signal: AbortSignal) =>
  pedir<Lugar[]>(`/lugares?q=${encodeURIComponent(texto)}`, signal);

/** El lugar conocido más cercano a un punto, si hay alguno a pocas cuadras. */
export const lugarCerca = ([lat, lng]: Punto, signal: AbortSignal) =>
  pedir<Lugar | null>(`/lugares/cerca?lat=${lat}&lng=${lng}`, signal);

/** Líneas cargadas de cada transporte. */
export async function contarLineas(signal: AbortSignal): Promise<Partial<Record<Modo, number>>> {
  return (await pedir<{ lineas: Partial<Record<Modo, number>> }>("/lineas", signal)).lineas;
}
