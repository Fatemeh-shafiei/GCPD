FROM hub.hamdocker.ir/node:20-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# RUN npm run build

RUN npm install -g serve

RUN addgroup -g 1001 -S nodejs && \
  adduser -S nodejs -u 1001 -G nodejs && \
  chown -R nodejs:nodejs /app
USER nodejs

EXPOSE 3000

CMD ["serve", "-s", "dist", "-l", "3000"]
