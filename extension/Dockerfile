FROM postgres:16

RUN apt-get update && apt-get install -y \
    build-essential \
    g++ \
    postgresql-server-dev-16 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src/pg_wal_pulse
COPY . .

RUN make && make install
