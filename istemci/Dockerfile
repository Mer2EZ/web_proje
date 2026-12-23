FROM node:24-alpine AS insa
WORKDIR /uygulama

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:1.30-alpine AS servis
COPY --from=insa /uygulama/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80 443
