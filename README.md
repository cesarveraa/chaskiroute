# ChaskiRoute

Planificador de viajes en transporte público para La Paz y El Alto, Bolivia. Marcas dos puntos en el mapa y propone cómo llegar combinando minibús, PumaKatari, teleférico y caminata.

> 🏆 **Tercer lugar en el Premio Nacional a la Innovación Tecnológica**, 3.ª versión, organizado por la ADSIB (septiembre de 2025).

![Portada de ChaskiRoute con el buscador de viajes](docs/capturas/portada.jpg)

![Viaje de Obrajes al centro con dos líneas de teleférico](docs/capturas/escritorio.png)

*Las capturas usan recorridos de colaboradores de OpenStreetMap.*

## Qué hace

- Busca viajes con hasta tres transbordos y muestra varias opciones.
- Detalla cada tramo: qué línea tomar, cuánto caminar y cuánto esperar.
- Permite elegir qué transportes usar.
- Dibuja el viaje en el mapa y funciona en el celular.
- Busca lugares por nombre: plazas, zonas, avenidas, estaciones.
- Estima el precio y el CO₂ por persona de cada opción.
- Tiene una portada con búsqueda rápida, viajes de ejemplo y las tarifas de cada transporte.
- Guarda el viaje en la dirección de la página: `/viaje/?desde=lat,lng&hasta=lat,lng`.
- Su servidor también atiende a [Ayi](https://github.com/cesarveraa/ayi), la app para celular, con cuentas y líneas registradas por las personas.

<img src="docs/capturas/movil.png" alt="El mismo viaje en un celular" width="300">

## Estado

Este repositorio reúne en un solo proyecto la web y las API de 2025, reescritas en 2026. **El siguiente paso de esta idea es [Bolmi](https://github.com/cesarveraa/bolmi)**, donde estamos trabajando en nuevas apps de transporte.

- **Recorridos:** el repositorio trae una red de ejemplo inventada y un programa que descarga los [recorridos abiertos de OpenStreetMap](datos/LEEME.md). Los que juntamos nosotros no se publican; si te interesan, [escríbeme](#contacto).
- **Tiempos, precios y emisiones:** son estimados, sin horarios ni datos en tiempo real.

## Cómo funciona

El cálculo usa **RAPTOR**, un algoritmo de rutas para transporte público que avanza por rondas: cada ronda agrega un vehículo y guarda lo más temprano que se puede llegar a cada lugar.

Los datos traen el trazado de cada línea, pero no sus paradas. Para combinar líneas, la API:

1. Agrupa los puntos cercanos en nodos, con una cuadrícula de 80 m.
2. Permite transbordos en un mismo nodo o caminando hasta 250 m.
3. Corre RAPTOR sobre esos nodos.
4. Prefiere el viaje directo: cada transbordo pesa como 8 minutos más.
5. Junta las líneas que hacen el mismo tramo, para tomar la que pase primero.
6. Para dar otra opción, repite la búsqueda sin esas líneas.

### Mejoras de la versión de 2026

- Una sola API para todos los transportes; antes había cuatro.
- Transbordos más precisos, con caminata entre líneas cercanas.
- Varias opciones por viaje, cada una con sus tramos y tiempos.
- Un servidor compartido con Ayi: cuentas, líneas registradas y búsqueda de lugares.
- 91 pruebas automáticas.

### Líneas registradas

Desde Ayi, cualquier persona con cuenta puede registrar una línea marcando sus paradas. La usa enseguida en sus búsquedas; las demás la ven cuando un administrador la publica.

Las contraseñas se guardan cifradas con scrypt y hay un tope de intentos. Para dar permiso de administrador:

```bash
cd api && .venv/bin/python -m app.admin dar correo@ejemplo.com
```

### Límites de uso

Cada persona puede hacer 60 búsquedas por minuto y 500 por día: con sesión se cuentan por cuenta y sin sesión por IP. Hay además un tope por red para todas sus cuentas juntas. Con recorridos privados también se limita cuántas líneas distintas ve cada quien al día. Al llegar al tope, la API responde `429` con `Retry-After`.

## Tecnología

- **API:** Python, FastAPI y Pydantic. La red se carga en memoria; las cuentas y las líneas registradas van en SQLite.
- **Web:** Next.js, React, TypeScript, Tailwind CSS y Leaflet, con mapas de OpenStreetMap. Se exporta como sitio estático.
- **Calidad:** pytest, Ruff y GitHub Actions.

```text
api/     Motor de rutas, API y pruebas
web/     Interfaz con el mapa
datos/   Red de ejemplo
docs/    Capturas
```

| Ruta | Para qué |
| --- | --- |
| `POST /viajes` | Opciones de viaje entre dos puntos |
| `GET /lugares`, `/lugares/cerca` | Buscar un lugar por nombre o por cercanía |
| `GET /lineas`, `/red` | Líneas cargadas y sus recorridos, si son abiertos |
| `/lineas/registradas` | Ver, registrar, corregir, publicar y borrar líneas |
| `/cuentas`, `/sesiones`, `/cuenta` | Registrarse, entrar, salir y borrar la cuenta |

Con el servidor encendido, `/docs` muestra todos los detalles.

## Cómo correrlo

Todo junto con Docker, en `http://localhost:8000`:

```bash
python3 datos/descargar_osm.py   # opcional: recorridos de OpenStreetMap
docker compose up --build
```

Por separado, con Python 3.12 o posterior y Node.js 22:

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
| `CHASKI_BASE` | API | Archivo de cuentas y líneas registradas | `datos/servidor.db` |
| `CHASKI_LINEAS_POR_DIA` | API | Líneas distintas que ve una persona al día, con recorridos privados | 100 |
| `CHASKI_WEB` | API | Carpeta de la web compilada, para servir todo junto | Sin web |

**Pruebas:**

```bash
cd api
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
.venv/bin/ruff check .
```

## Historia

- **2024, [Ayi](https://github.com/cesarveraa/ayi):** primera idea, una app en Flutter hecha en equipo y presentada en FUNCTEC.
- **2025, ChaskiRoute:** versión web premiada por la ADSIB.
- **2026, Bolmi:** la idea continúa en [nuevas apps](https://github.com/cesarveraa/bolmi) para pasajeros y conductores. ChaskiRoute queda aquí, unificado y reescrito.

## Autores

Proyecto de 2025: [Cesar Vera](https://github.com/cesarveraa) y Andrea Fernández Laffertt, Universidad Católica Boliviana "San Pablo".

Versión de 2026: Cesar Vera.

Mapas, lugares y recorridos abiertos: © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), con licencia ODbL.

## Contacto

Cesar Vera: [LinkedIn](https://www.linkedin.com/in/cesar-mateo-vera) o [cesar.vera.andrade@gmail.com](mailto:cesar.vera.andrade@gmail.com).
