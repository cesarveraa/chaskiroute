import type { Metadata } from "next";
import { Planificador } from "@/components/planificador";

export const metadata: Metadata = { title: "Planifica tu viaje | ChaskiRoute" };

export default function Viaje() {
  return <Planificador />;
}
