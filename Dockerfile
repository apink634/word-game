# Word Chain, packaged to run on my server behind Traefik.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    WORDGAME_DATABASE=/data/wordchain.sqlite3 \
    WORDGAME_SECURE_COOKIES=1 \
    WORDGAME_BEHIND_PROXY=1

WORKDIR /srv/app
COPY requirements.txt ./
RUN pip install -r requirements.txt gunicorn==23.0.0

COPY wordgame ./wordgame

RUN useradd --uid 10001 --no-create-home app \
    && mkdir /data /srv/app/instance && chown app /data /srv/app/instance && chmod 700 /data
USER app
VOLUME /data
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=4)"
# One worker so the secret key and SQLite file are shared; threads handle several players.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "wordgame:create_app()"]
