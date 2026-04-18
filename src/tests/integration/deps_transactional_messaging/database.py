#
# Copyright © 2021 DEPS All Rights Reserved. All information
# contained herein is, and remains the property of DEPS and/or
# its suppliers and is protected by international intellectual property law.
# Dissemination of this information or reproduction of this material is strictly
# forbidden, unless prior written permission is obtained from DEPS
#

from contextlib import contextmanager
from enum import Enum

from sqlalchemy import create_engine
from sqlalchemy.engine.base import Connection, Engine
from sqlalchemy.engine.url import URL


class DBDialect(Enum):
    POSTGRES = "postgresql"


class DBDriver(Enum):
    PG8000 = "pg8000"


class Database:
    def __init__(
        self,
        username: str,
        password: str,
        host: str,
        port: int,
        database: str,
        dialect: DBDialect = DBDialect.POSTGRES,
        driver: DBDriver = DBDriver.PG8000,
        metaflags: dict = None,
    ) -> None:
        self.username = username
        self.password = password
        self.host = host
        self.port = port
        self.database = database
        self.dialect = dialect
        self.driver = driver

        self.drivename = f"{dialect.value}+{driver.value}"
        self.metaflags = metaflags if metaflags is not None else {}

    def configure_connection(self, connection) -> Connection:
        return connection.execution_options(autocommit=False)

    @contextmanager
    def connect(self):
        engine_url = URL(
            drivername=self.drivename,
            username=self.username,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.database,
            query=self.metaflags,
        )
        engine = create_engine(engine_url, pool_size=5)

        # There is version conflict (sqlalchemy 1.3 - pg8000). This is solution according comment:
        # https://github.com/sqlalchemy/sqlalchemy/issues/5645#issuecomment-707879323
        if self.dialect == DBDialect.POSTGRES and self.driver == DBDriver.PG8000:
            engine.dialect.description_encoding = None

        connection = engine.connect()
        connection = self.configure_connection(connection)

        try:
            yield connection

        finally:
            connection.close()
