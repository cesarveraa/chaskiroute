# Datos

`ejemplo.csv` es una red **inventada** de seis líneas sobre el mapa de La Paz. Sirve para probar el proyecto; no corresponde a rutas reales.

Los recorridos reales no se publican. Si te interesan, escribe a César Vera por [LinkedIn](https://www.linkedin.com/in/cesar-mateo-vera) o a [cesar.vera.andrade@gmail.com](mailto:cesar.vera.andrade@gmail.com).

## Usar tus propios datos

Guarda uno o más CSV en `datos/privado/`, que git ignora. Si hay alguno, la API los usa en lugar del ejemplo:

```csv
linea,modo,sentido,orden,lat,lng
Mi línea,minibus,Ida,0,-16.5000,-68.1300
Mi línea,minibus,Ida,1,-16.5010,-68.1290
```

`modo` puede ser `minibus`, `pumakatari` o `teleferico`.
