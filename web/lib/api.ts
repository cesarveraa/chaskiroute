const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Punto = [lat: number, lng: number];
export type Modo = "minibus" | "pumakatari" | "teleferico";

export interface Tramo {
  tipo: Modo | "caminata";
  linea: string | null;
  sentido: string | null;
  distancia_m: number;
  duracion_min: number;
  espera_min: number;
  trazo: Punto[];
}

export interface Viaje {
  duracion_min: number;
  transbordos: number;
  caminata_m: number;
  tramos: Tramo[];
}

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
  if (!respuesta.ok) throw new Error(`La API respondió ${respuesta.status}`);
  return respuesta.json();
}

/** Líneas cargadas de cada transporte. */
export async function contarLineas(signal: AbortSignal): Promise<Partial<Record<Modo, number>>> {
  const respuesta = await fetch(`${API_URL}/lineas`, { signal });
  if (!respuesta.ok) throw new Error(`La API respondió ${respuesta.status}`);
  return (await respuesta.json()).lineas;
}
