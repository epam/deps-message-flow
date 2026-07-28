ARG REPOSITORY_URL
FROM ${REPOSITORY_URL:+$REPOSITORY_URL/base/}python:3.9.7-slim

RUN apt-get update \
    && apt-get install --no-install-recommends -y \
        # deps for installing poetry
        curl \
        # deps for building python deps
        build-essential \
        # deps for using opencv
        libgl1-mesa-glx

ENV LD_LIBRARY_PATH="$LD_LIBRARY_PATH:/usr/local/lib" \
    PYTHONUNBUFFERED=1 \
    LC_ALL=C

WORKDIR /app/

# Copy poetry.lock* in case it doesn't exist in the repo
COPY ./src/pyproject.toml ./src/poetry.lock* /app/
COPY .copyright.tmpl /
COPY ./src /app

# Upgrade pip version so cryptography wheel could be installed
RUN pip install pip==24.3.1 poetry~=1.5.0 && poetry config virtualenvs.create false && \
    poetry install --no-interaction --no-ansi --no-root -E deps-rabbitmq -E deps-kafka -E deps-asb -E deps-gcp-pubsub -E deps-transactional-messaging -E deps-integrations

ENV PYTHONPATH=/app
