# WHY a multi-stage build: the Node.js toolchain (npm, all devDependencies,
# the TypeScript compiler) is only needed to PRODUCE the static JS/CSS/HTML
# bundle. Shipping Node itself in the runtime image would be ~200MB of
# completely unused weight — the final container only needs a static file
# server (Nginx), which is a fraction of the size and has near-zero attack
# surface for a static site.

FROM node:22-slim AS build
WORKDIR /app

# WHY copy package*.json before the rest of the source: Docker layer caching
# means `npm install` only re-runs when dependencies actually change, not on
# every source-code edit — this makes repeated local builds much faster.
COPY package*.json ./
RUN npm ci

COPY . .

# WHY VITE_API_PROXY_TARGET is NOT passed here: that variable only affects
# the Vite DEV server's proxy (see vite.config.ts). The production build
# talks to the backend via relative /api paths that Nginx proxies at
# request-time (see nginx/default.conf) — no backend URL is baked into the
# JS bundle, which is exactly what keeps this image redeployable behind any
# domain without a rebuild.
RUN npm run build

FROM nginx:1.27-alpine AS runtime

# WHY a container-local Nginx config for serving static files (distinct from
# the top-level nginx/default.conf which acts as the whole-stack reverse
# proxy in docker-compose): this one only needs to know how to serve a
# single-page app (fall back to index.html for client-side routing) — it
# does not need to know about the backend at all.
COPY nginx.spa.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
