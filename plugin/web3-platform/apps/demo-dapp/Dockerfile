# syntax=docker/dockerfile:1
FROM node:20-alpine AS build
WORKDIR /repo
RUN corepack enable && corepack prepare pnpm@9.15.4 --activate
COPY pnpm-workspace.yaml package.json pnpm-lock.yaml tsconfig.base.json ./
COPY packages ./packages
COPY apps ./apps
COPY contracts/package.json ./contracts/package.json
COPY tests/package.json ./tests/package.json
RUN pnpm install --frozen-lockfile=false
ARG VITE_REOWN_PROJECT_ID=
ARG VITE_API_BASE_URL=http://localhost:8787
ENV VITE_REOWN_PROJECT_ID=$VITE_REOWN_PROJECT_ID
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN pnpm --filter @web3coders/demo-dapp... run build

FROM nginx:1.27-alpine
COPY --from=build /repo/apps/demo-dapp/dist /usr/share/nginx/html
COPY apps/demo-dapp/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
