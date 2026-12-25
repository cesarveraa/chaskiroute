# ChaskiRoute

Planificador de viajes en transporte público para La Paz y El Alto, Bolivia. Marcas dos puntos en el mapa y propone cómo llegar combinando minibús, PumaKatari, teleférico y caminata.

> 🏆 **Tercer lugar en el Premio Nacional a la Innovación Tecnológica**, 3.ª versión, organizado por la ADSIB (septiembre de 2025).

![Viaje de Obrajes al centro con dos líneas de teleférico](docs/capturas/escritorio.png)

*Las capturas usan datos reales del teleférico.*

## Qué hace

- Busca viajes con hasta tres transbordos y muestra varias opciones.
- Detalla cada tramo: qué línea tomar, cuánto caminar y cuánto esperar.
- Permite elegir qué transportes usar.
- Dibuja el viaje en el mapa y funciona en el celular.
- Guarda el viaje en la dirección de la página: `?desde=lat,lng&hasta=lat,lng`.

<img src="docs/capturas/movil.png" alt="El mismo viaje en un celular" width="300">

## Estado

Este repositorio reúne en un solo proyecto la web y las API de 2025, reescritas en 2026. **El siguiente paso de esta idea es [Bolmi](https://github.com/cesarveraa/bolmi)**, donde estamos trabajando en nuevas apps de transporte.

- **Recorridos:** los reales no se publican. El repositorio trae una [red de ejemplo inventada](datos/LEEME.md) para probarlo.
- **Tiempos:** son estimados, sin horarios ni datos en tiempo real.

¿Te interesan los recorridos? [Escríbeme](#contacto).

## Cómo funciona

El cálculo usa **RAPTOR**, un algoritmo de rutas para transporte público que avanza por rondas: cada ronda agrega un vehículo y guarda lo más temprano que se puede llegar a cada lugar.

Los datos traen el trazado de cada línea, pero no sus paradas. Para combinar líneas, la API:

1. Agrupa los puntos cercanos en nodos, con una cuadrícula de 80 m.
2. Permite transbordos en un mismo nodo o caminando hasta 250 m.
3. Corre RAPTOR sobre esos nodos.
4. Para dar otra opción, repite la búsqueda sin la línea principal de las anteriores.

### Mejoras de la versión de 2026

- Una sola API para todos los transportes; antes había cuatro.
- Transbordos más precisos, con caminata entre líneas cercanas.
- Varias opciones por viaje, cada una con sus tramos y tiempos.
- 47 pruebas automáticas.

## Tecnología

- **API:** Python, FastAPI y Pydantic. Carga la red en memoria, sin base de datos.
- **Web:** Next.js, React, TypeScript, Tailwind CSS y Leaflet, con mapas de OpenStreetMap. Se exporta como sitio estático.
- **Calidad:** pytest, Ruff y GitHub Actions.

```text
api/     Motor de rutas, API y pruebas
web/     Interfaz con el mapa
datos/   Red de ejemplo
docs/    Capturas
```

## Cómo correrlo

Necesitas Python 3.12 o posterior y Node.js 22.

**API**, en `http://localhost:8000`:

```bash
cd api
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

**Web**, en `http://localhost:3000`, desde otra terminal:

```bash
cd web
npm ci
npm run dev
```

| Variable | Dónde | Uso | Por defecto |
| --- | --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Web | Dirección de la API | `http://localhost:8000` |
| `CHASKI_ORIGENES` | API | Webs autorizadas, separadas por comas | `http://localhost:3000` |
| `CHASKI_DATOS` | API | Carpeta de datos | `datos/` |

**Pruebas:**

```bash
cd api
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
.venv/bin/ruff check .
```

## Historia

- **2024, Ayi:** primera idea, una app en Flutter hecha en equipo y presentada en FUNCTEC.
- **2025, ChaskiRoute:** versión web premiada por la ADSIB.
- **2026, Bolmi:** la idea continúa en [nuevas apps](https://github.com/cesarveraa/bolmi) para pasajeros y conductores. ChaskiRoute queda aquí, unificado y reescrito.

## Autores

Proyecto de 2025: [Cesar Vera](https://github.com/cesarveraa) y Andrea Fernández Laffertt, Universidad Católica Boliviana "San Pablo".

Versión de 2026: Cesar Vera.

## Contacto

Cesar Vera: [LinkedIn](https://www.linkedin.com/in/cesar-mateo-vera) o [cesar.vera.andrade@gmail.com](mailto:cesar.vera.andrade@gmail.com).
