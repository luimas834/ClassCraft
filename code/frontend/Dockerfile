# The frontend image, in three stages.
#
# `dev` runs the Vite dev server with hot reload and is what the development
# stack uses. `build` turns the source into static files. `prod` copies those
# files into Caddy, a small web server that also forwards the API and gets
# the HTTPS certificate by itself.

FROM node:24-alpine AS dev

WORKDIR /app

# Install the packages on their own layer, so a code change does not repeat it.
# `npm ci` follows package-lock.json exactly, so the image, every laptop and the
# checks on GitHub use the same versions.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]


# The build stage exists only to produce `dist/`. Nothing it installs ends up
# in the image that runs, which is why the production image is small and holds
# no build tools.
FROM node:24-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

RUN npm run build


FROM caddy:2-alpine AS prod

# The built page and the one file that says how to serve it.
COPY --from=build /app/dist /srv
COPY Caddyfile /etc/caddy/Caddyfile

EXPOSE 80
EXPOSE 443
