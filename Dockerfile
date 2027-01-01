FROM python:3.12-slim-trixie AS base
WORKDIR /library
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY reader_assets.py ./
RUN python -c "from pathlib import Path; import reader_assets; reader_assets.load(Path('.reader-cache'), install=True)" && chmod -R a+rX .reader-cache

FROM base AS test
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash build-essential chromium fonts-noto-cjk git nodejs rustc cargo procps file \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==2.2.6 pandas==2.2.3 playwright==1.51.0
COPY . .
ENV HOME=/tmp
USER 10001:10001
ENTRYPOINT ["bash","docker/check.sh"]
CMD ["all"]

FROM base AS reader
COPY . .
USER 10001:10001
EXPOSE 8765
HEALTHCHECK --interval=15s --start-period=5s --timeout=4s --retries=3 \
    CMD ["python", "-c", "import urllib.request; assert b'/vendor/' in urllib.request.urlopen('http://127.0.0.1:8765/', timeout=3).read()"]
CMD ["python","reader.py","--bind","0.0.0.0"]
