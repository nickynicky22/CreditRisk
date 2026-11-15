# LOT 5 — image frontend : build statique puis nginx non privilégié.
# Le même conteneur sert les fichiers et joue le rôle de reverse proxy HTTPS
# vers l'API (voir nginx/default.conf.template). Aucun secret dans l'image.
FROM node:22-alpine AS build

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .

# En production, l'interface appelle /api (même origine). Surchargeable au build.
ARG VITE_API_BASE_URL=/api
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine

# Le processus nginx tourne sous l'utilisateur nginx (UID 101) fourni par l'image.
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080 8443

HEALTHCHECK --interval=30s --timeout=4s --start-period=10s --retries=3 \
    CMD wget -qO- http://127.0.0.1:8080/healthz >/dev/null || exit 1
