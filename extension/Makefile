MODULE_big = pg_wal_pulse
OBJS = pg_wal_pulse.o
EXTENSION = pg_wal_pulse
DATA = pg_wal_pulse--1.0.sql

PG_CXXFLAGS = -std=c++17
SHLIB_LINK = -lstdc++

PG_CONFIG = pg_config
PGXS := $(shell $(PG_CONFIG) --pgxs)
include $(PGXS)
