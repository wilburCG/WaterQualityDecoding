FROM node:22-bookworm-slim

WORKDIR /app

ARG INTERNAL_API_ORIGIN=http://wqd-backend:8000
ENV INTERNAL_API_ORIGIN=${INTERNAL_API_ORIGIN}
ARG NEXT_PUBLIC_AMAP_KEY
ENV NEXT_PUBLIC_AMAP_KEY=${NEXT_PUBLIC_AMAP_KEY}

COPY package.json ./
RUN npm install --registry=https://registry.npmmirror.com --no-audit --no-fund

COPY . .
RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
