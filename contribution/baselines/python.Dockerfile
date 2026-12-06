# The source CI uses Ubuntu/Python 3.13; this is a separate Debian-based
# offline baseline, not an assertion of exact source-runner parity.
FROM python:3.13-bookworm
WORKDIR /work
COPY . .
RUN python -m pip install --no-cache-dir -e . playwright==1.65.3 \
    && python -m playwright install --with-deps chromium
