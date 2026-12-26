"use client";

import { Bus, BusFront, CableCar, Coins, type LucideIcon, MapPin, Trophy, Zap } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { type Modo, type Punto, contarLineas } from "@/lib/api";
import { enlaceViaje } from "@/lib/enlace";
import { Buscador } from "./buscador";
import { Marca } from "./marca";

const TARJETA = "rounded-xl bg-white/80 shadow-lg backdrop-blur-md";

const EJEMPLOS: { nombre: string; desde: Punto; hasta: Punto }[] = [
  { nombre: "Cementerio General a Plaza España", desde: [-16.49665, -68.15133], hasta: [-16.51435, -68.12841] },
  { nombre: "Ceja de El Alto a Irpavi", desde: [-16.50428, -68.16145], hasta: [-16.5381, -68.08729] },
  { nombre: "Terminal de Buses a Obrajes", desde: [-16.48871, -68.14177], hasta: [-16.52719, -68.10837] },
];

const VENTAJAS: { icono: LucideIcon; estilo: string; titulo: string; texto: string }[] = [
  {
    icono: Zap,
    estilo: "bg-blue-100 text-blue-700",
    titulo: "Rutas inteligentes",
    texto: "Combina minibús, PumaKatari, teleférico y caminata, y te muestra varias opciones para el mismo viaje.",
  },
  {
    icono: MapPin,
    estilo: "bg-green-100 text-green-700",
    titulo: "Selección en el mapa",
    texto: "Escribe una plaza, una zona o una avenida. Si no la encuentras, toca el punto en el mapa.",
  },
  {
    icono: Coins,
    estilo: "bg-orange-100 text-orange-700",
    titulo: "Precio antes de salir",
    texto: "Cada opción estima cuánto vas a pagar, cuánto tardas, cuánto caminas y cuánto CO₂ emite.",
  },
];

// Los precios son los de datos/tarifas.json.
const TRANSPORTES: { modo: Modo; icono: LucideIcon; borde: string; texto: string; titulo: string; precio: string; datos: string[] }[] = [
  {
    modo: "minibus",
    icono: Bus,
    borde: "border-t-[#ff9f43]",
    texto: "text-orange-700",
    titulo: "Minibús",
    precio: "Bs 3, y Bs 3,50 en tramos largos",
    datos: ["Se toma en la calle: levanta la mano para que pare.", "Avisa al conductor antes de tu esquina.", "Lleva monedas para pagar."],
  },
  {
    modo: "pumakatari",
    icono: BusFront,
    borde: "border-t-[#1dd1a1]",
    texto: "text-green-700",
    titulo: "PumaKatari",
    precio: "Bs 3,50, y Bs 0,80 por transbordo",
    datos: ["Sube y baja solo en sus paradas.", "Es el bus municipal de La Paz.", "Cada ruta tiene su recorrido fijo."],
  },
  {
    modo: "teleferico",
    icono: CableCar,
    borde: "border-t-[#3498db]",
    texto: "text-blue-700",
    titulo: "Teleférico",
    precio: "Bs 3, y Bs 2 por cada línea más",
    datos: ["Une La Paz y El Alto por el aire.", "Cada línea se reconoce por su color.", "Puedes cambiar de línea dentro de la estación."],
  },
];

export function Portada() {
  const router = useRouter();
  const [lineas, setLineas] = useState<Partial<Record<Modo, number>> | null>(null);

  useEffect(() => {
    // Los viajes compartidos antes de que existiera esta portada apuntan aquí.
    if (new URLSearchParams(window.location.search).has("desde")) {
      router.replace(`/viaje/${window.location.search}`);
      return;
    }
    const control = new AbortController();
    contarLineas(control.signal).then(setLineas, () => {});
    return () => control.abort();
  }, [router]);

  const cifras = lineas && [
    { color: "text-orange-700", numero: lineas.minibus ?? 0, nombre: "Líneas de minibús" },
    { color: "text-green-700", numero: lineas.pumakatari ?? 0, nombre: "Rutas PumaKatari" },
    { color: "text-blue-700", numero: lineas.teleferico ?? 0, nombre: "Líneas de teleférico" },
    {
      color: "text-purple-700",
      numero: Object.values(lineas).reduce((suma, n) => suma + n, 0),
      nombre: "En total en el mapa",
    },
  ];

  return (
    <div className="relative min-h-dvh overflow-hidden bg-gradient-to-br from-blue-50 via-white to-green-50">
      <div aria-hidden className="pointer-events-none absolute inset-0">
        <div className="mancha -right-40 -top-40 bg-blue-200" />
        <div className="mancha left-10 top-40 bg-yellow-200 [animation-delay:4s]" />
        <div className="mancha -left-40 top-[38rem] bg-green-200 [animation-delay:2s]" />
      </div>

      <div className="relative">
        <header className="border-b border-slate-200 bg-white/80 shadow-sm backdrop-blur-md">
          <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3">
              <Marca />
              <div>
                <p className="text-xl font-bold leading-tight">ChaskiRoute</p>
                <p className="hidden text-sm text-slate-600 sm:block">Tu guía de transporte urbano</p>
              </div>
            </div>
            <nav>
              <a
                href="#transportes"
                className="flex min-h-11 items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium hover:bg-slate-50"
              >
                <Bus aria-hidden className="size-4" />
                Transportes
              </a>
            </nav>
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8">
          <div className="mb-10 text-center sm:mb-12">
            <p className="mb-5 inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-marca-azul to-marca-verde px-4 py-2 text-sm font-medium text-white">
              <Trophy aria-hidden className="size-4 shrink-0" />
              Tercer lugar, Premio Nacional a la Innovación Tecnológica 2025
            </p>
            <h1 className="mx-auto mb-6 max-w-4xl text-balance text-4xl font-bold sm:text-5xl">
              Del punto A al punto B,{" "}
              <span className="bg-gradient-to-r from-marca-azul to-marca-verde bg-clip-text text-transparent">
                de la manera más eficiente
              </span>
            </h1>
            <p className="mx-auto max-w-3xl text-pretty text-lg text-slate-600 sm:text-xl">
              Descubre cómo llegar por La Paz y El Alto en minibús, PumaKatari y teleférico.
            </p>
          </div>

          <section aria-label="Buscar un viaje" className="relative z-10 mx-auto mb-16 max-w-4xl rounded-xl bg-white/90 p-5 shadow-2xl backdrop-blur-md sm:p-8">
            <Buscador />
            <div className="mt-6 border-t border-slate-200 pt-5 text-center">
              <p className="mb-3 text-sm text-slate-600">O prueba con uno de estos viajes</p>
              <ul className="flex flex-wrap justify-center gap-2">
                {EJEMPLOS.map(({ nombre, desde, hasta }) => (
                  <li key={nombre}>
                    <Link
                      href={enlaceViaje(desde, hasta)}
                      className="flex min-h-11 items-center rounded-full border border-slate-300 bg-white px-4 text-sm font-medium hover:border-marca-azul hover:text-marca-azul"
                    >
                      {nombre}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          </section>

          {cifras && (
            <dl className="mb-16 grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-4">
              {cifras.map(({ color, numero, nombre }) => (
                <div key={nombre} className={`${TARJETA} flex flex-col-reverse p-6 text-center`}>
                  <dt className="text-sm text-slate-600">{nombre}</dt>
                  <dd className={`mb-2 text-3xl font-bold ${color}`}>{numero}</dd>
                </div>
              ))}
            </dl>
          )}

          <section aria-label="Qué puedes hacer" className="mb-20 grid gap-6 md:grid-cols-3 md:gap-8">
            {VENTAJAS.map(({ icono: Icono, estilo, titulo, texto }) => (
              <article key={titulo} className={`${TARJETA} p-6`}>
                <span className={`mb-4 grid size-12 place-items-center rounded-lg ${estilo}`}>
                  <Icono aria-hidden />
                </span>
                <h2 className="mb-2 text-lg font-semibold">{titulo}</h2>
                <p className="text-slate-600">{texto}</p>
              </article>
            ))}
          </section>

          <section id="transportes" aria-labelledby="titulo-transportes" className="mb-20 scroll-mt-8">
            <h2 id="titulo-transportes" className="mb-2 text-3xl font-bold">
              Cómo se usa cada transporte
            </h2>
            <p className="mb-8 text-slate-600">Tarifas generales de diciembre de 2026.</p>
            <div className="grid gap-6 md:grid-cols-3 md:gap-8">
              {TRANSPORTES.map(({ modo, icono: Icono, borde, texto, titulo, precio, datos }) => (
                <article key={modo} className={`${TARJETA} border-t-4 p-6 ${borde}`}>
                  <h3 className={`flex items-center gap-2 text-xl font-semibold ${texto}`}>
                    <Icono aria-hidden />
                    {titulo}
                  </h3>
                  <p className="mb-4 mt-2 font-medium">{precio}</p>
                  <ul className="list-disc space-y-1.5 pl-5 text-slate-600">
                    {datos.map((dato) => (
                      <li key={dato}>{dato}</li>
                    ))}
                  </ul>
                </article>
              ))}
            </div>
          </section>

          <section className="grid items-center gap-8 overflow-hidden rounded-2xl bg-gradient-to-r from-marca-azul to-marca-verde px-6 pt-10 text-white md:grid-cols-[1fr_auto] md:px-12 md:pt-12">
            <div className="md:pb-12">
              <h2 className="mb-3 text-3xl font-bold">Ayi, la app para el celular</h2>
              <p className="mb-6 max-w-xl text-lg">
                Usa las mismas rutas que ChaskiRoute. También calcula el viaje en taxi y te deja registrar las líneas que
                conoces.
              </p>
              <a
                href="https://github.com/cesarveraa/ayi"
                className="inline-flex min-h-12 items-center rounded-lg bg-white px-6 font-semibold text-marca-azul hover:bg-blue-50"
              >
                Conocer Ayi
              </a>
            </div>
            <img
              src="/ayi.jpg"
              alt="Ayi en un celular: viaje en teleférico de 35 minutos por Bs 5"
              width={400}
              height={866}
              loading="lazy"
              className="mx-auto h-80 w-64 rounded-t-3xl border-x-8 border-t-8 border-slate-900 object-cover object-top"
            />
          </section>
        </main>

        <footer className="border-t border-slate-200 bg-white/80">
          <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 text-sm text-slate-600 sm:px-6 md:grid-cols-2 lg:px-8">
            <div className="space-y-1">
              <p>Creado en 2025 por Cesar Vera y Andrea Fernández Laffertt. Versión de 2026: Cesar Vera.</p>
              <p>Los recorridos pueden estar desactualizados. Tiempos, precios y emisiones son estimados.</p>
              <p>
                Mapas, lugares y recorridos: ©{" "}
                <a href="https://www.openstreetmap.org/copyright" className="underline">
                  colaboradores de OpenStreetMap
                </a>
                .
              </p>
            </div>
            <ul className="flex flex-wrap gap-x-6 gap-y-1 md:justify-end">
              {[
                ["Código", "https://github.com/cesarveraa/chaskiroute"],
                ["LinkedIn", "https://www.linkedin.com/in/cesar-mateo-vera"],
                ["Correo", "mailto:cesar.vera.andrade@gmail.com"],
              ].map(([nombre, enlace]) => (
                <li key={nombre}>
                  <a href={enlace} className="inline-flex min-h-11 items-center font-medium text-slate-800 underline">
                    {nombre}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </footer>
      </div>
    </div>
  );
}
