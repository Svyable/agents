# Browser dependency installation happens in a separate networked build.
FROM mcr.microsoft.com/playwright:v1.65.2-noble
WORKDIR /work
COPY . .
RUN npm install --no-save --no-package-lock playwright@1.65.2
