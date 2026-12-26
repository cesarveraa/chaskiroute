import type { Modo, Tramo } from "./api";

export const MODOS: Record<Modo, { nombre: string; color: string }> = {
  minibus: { nombre: "Minibús", color: "#c2410c" },
  pumakatari: { nombre: "PumaKatari", color: "#15803d" },
  teleferico: { nombre: "Teleférico", color: "#1d4ed8" },
};

const COLOR_TELEFERICO: Record<string, string> = {
  Roja: "#dc2626",
  Amarilla: "#ca8a04",
  Verde: "#16a34a",
  Azul: "#1d4ed8",
  Naranja: "#ea580c",
  Blanca: "#64748b",
  Celeste: "#0284c7",
  Morada: "#7e22ce",
  Cafe: "#78350f",
  Café: "#78350f",
  Plateada: "#6b7280",
};

export function colorDe(tramo: Tramo): string {
  if (tramo.tipo === "caminata") return "#475569";
  if (tramo.tipo === "teleferico") {
    return COLOR_TELEFERICO[tramo.linea ?? ""] ?? MODOS.teleferico.color;
  }
  return MODOS[tramo.tipo].color;
}

/** Otras líneas que sirven igual, sin alargar demasiado la lista. */
export function otrasLineas(lineas: string[]): string {
  const visibles = lineas.slice(0, 8).join(", ");
  return lineas.length > 8 ? `${visibles} y ${lineas.length - 8} más` : visibles;
}

export const bolivianos = (monto: number) => `Bs ${monto.toLocaleString("es-BO", { maximumFractionDigits: 2 })}`;

export function metros(distancia: number): string {
  return distancia < 1000
    ? `${Math.round(distancia / 10) * 10} m`
    : `${(distancia / 1000).toLocaleString("es-BO", { maximumFractionDigits: 1 })} km`;
}
