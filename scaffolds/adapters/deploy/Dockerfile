FROM python:3.13-slim@sha256:PLACEHOLDER_PIN_DIGEST_AT_ADOPTION
WORKDIR /app
COPY backend/ ./backend/
USER nobody
EXPOSE 8080
HEALTHCHECK --interval=30s CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/healthz')"
CMD ["python3", "backend/app.py"]
