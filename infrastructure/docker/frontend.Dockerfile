FROM node:22-alpine
WORKDIR /app/apps/web
COPY apps/web/package*.json ./
RUN npm ci || npm install
COPY apps/web ./
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
