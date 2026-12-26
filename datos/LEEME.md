# Datos

| Archivo | Qué es |
| --- | --- |
| `ejemplo.csv` | Red **inventada** de seis líneas sobre el mapa de La Paz, para probar el proyecto |
| `lugares.csv` | Nombres de plazas, zonas, avenidas y otros lugares |
| `tarifas.json` | Pasajes y consumo de cada transporte |
| `descargar_osm.py` | Descarga recorridos reales de OpenStreetMap |

## Recorridos de OpenStreetMap

```bash
python3 datos/descargar_osm.py
```

Crea `datos/osm.csv` con el teleférico, el PumaKatari y los minibuses de La Paz y El Alto que mapearon los colaboradores de OpenStreetMap. Si el archivo existe, la API lo usa en lugar del ejemplo. Puede haber líneas incompletas o desactualizadas.

`osm.csv` y `lugares.csv` son datos © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), con licencia [ODbL](https://opendatacommons.org/licenses/odbl/).

## Tus propios recorridos

Guarda uno o más CSV en `datos/privado/`, que git ignora. Si hay alguno, la API usa solo esos y no los entrega completos:

```csv
linea,modo,sentido,orden,lat,lng
Mi línea,minibus,Ida,0,-16.5000,-68.1300
Mi línea,minibus,Ida,1,-16.5010,-68.1290
```

`modo` puede ser `minibus`, `pumakatari` o `teleferico`. Con Docker, activa la línea de `datos/privado` en `compose.yml`.

Los recorridos que juntamos nosotros no se publican. Si te interesan, escribe a Cesar Vera por [LinkedIn](https://www.linkedin.com/in/cesar-mateo-vera) o a [cesar.vera.andrade@gmail.com](mailto:cesar.vera.andrade@gmail.com).

## Tarifas

Son las de adulto, de día y en efectivo, según lo publicado en 2026:

- Minibús: Bs 3 el tramo corto y Bs 3,50 el largo. Se toma como largo un tramo de más de 8 km.
- PumaKatari: Bs 3,50 y Bs 0,80 por transbordo.
- Teleférico: Bs 3 y Bs 2 por transbordo.
- Taxi: estimado, desde Bs 10.
