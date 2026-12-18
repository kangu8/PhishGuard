FROM node:24-bookworm
WORKDIR /work/frontend
COPY frontend/package*.json ./
RUN npm ci && npx playwright install --with-deps chromium
COPY frontend/demo.spec.cjs frontend/playwright.config.cjs ./
RUN mv /root/.cache/ms-playwright /opt/browsers && chown -R node:node /opt/browsers /work/frontend
ENV CI=1 PLAYWRIGHT_BROWSERS_PATH=/opt/browsers
USER node
CMD ["sh","-c","umask 077 && cat > /tmp/code && npm test"]
