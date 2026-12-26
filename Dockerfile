# La web y la API en un solo contenedor. La API entrega la web ya compilada.
FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web .
RUN NEXT_PUBLIC_API_URL= npm run build

FROM python:3.12-slim-bookworm
WORKDIR /srv/api
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api/app app
COPY datos /srv/datos
COPY --from=web /web/out /srv/web
ENV CHASKI_WEB=/srv/web CHASKI_BASE=/base/servidor.db PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 chaski && mkdir /base && chown chaski /base
USER chaski
VOLUME /base
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"
# Un solo proceso: los topes de uso y la red viven en memoria.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
