FROM node:20-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM alpine:latest

WORKDIR /app

COPY --from=builder /app/dist /app/dist

CMD ["sh", "-c", "rm -rf /usr/share/nginx/html/* && cp -r /app/dist/* /usr/share/nginx/html/ && echo 'Frontend files copied successfully' && tail -f /dev/null"]
