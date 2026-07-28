# DEPS Message Flow 

## Description
DEPS MessageFlow - package that contains pub/sub interfaces and provides extra packages
that allow messaging between services using different pub/sub implementations (google pub/sub, rabbitmq, etc.)

## Building
First you need to setup env variables.
To do that run
```console
make install
```

Then open `.env` file and edit required variables.
When env variables are all set up, we can build docker image:

```console
docker-compose build
```

DEPS Pubsub has several available extra packages:
- `deps-gcp-pubsub`

To install it, run:
```console
poetry install -E deps-gcp-pubsub
```

## Local development

### General workflow

By default, the dependencies are managed with [Poetry](https://python-poetry.org/), go there and install it.

You can install all the dependencies with:

```console
$ poetry install
```

Before installing dependencies poetry creates virtual environment.
Then you can activate venv using next command:

```console
$ poetry shell
```

Now you are ready to develop project locally.

## Requirements

* [Docker](https://www.docker.com/).
* [Docker Compose](https://docs.docker.com/compose/install/).
* [Poetry](https://python-poetry.org/) for Python package and environment management.

