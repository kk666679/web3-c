# syntax=docker/dockerfile:1
FROM node:20-alpine AS base
WORKDIR /repo
RUN corepack enable && corepack prepare pnpm@9.15.4 --activate

FROM base AS deps
COPY pnpm-workspace.yaml package.json pnpm-lock.yaml tsconfig.base.json ./
COPY packages ./packages
COPY apps/backend/package.json ./apps/backend/package.json
COPY apps/demo-dapp/package.json ./apps/demo-dapp/package.json
COPY contracts/package.json ./contracts/package.json
COPY tests/package.json ./tests/package.json
RUN pnpm install --frozen-lockfile=false

FROM base AS build
COPY --from=deps /repo /repo
COPY . .
RUN pnpm --filter @web3coders/backend... run build

FROM node:20-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
RUN addgroup -S app && adduser -S app -G app
COPY --from=build /repo/apps/backend/dist ./dist
COPY --from=build /repo/apps/backend/package.json ./package.json
COPY --from=build /repo/node_modules ./node_modules
COPY --from=build /repo/packages ./packages
RUN mkdir -p /app/data && chown -R app:app /app
USER app
EXPOSE 8787
CMD ["node", "dist/server.js"]
