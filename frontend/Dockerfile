# Frontend Dockerfile for Vite development
FROM node:20-alpine AS builder
WORKDIR /app

# Install dependencies (package.json only)
COPY package.json .
COPY package-lock.json* .
RUN npm install --silent

# Copy source
COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
