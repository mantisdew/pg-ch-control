CREATE FUNCTION get_wal_lsn()
RETURNS pg_lsn
AS 'MODULE_PATHNAME', 'get_wal_lsn'
LANGUAGE C STRICT;

CREATE FUNCTION get_wal_health(
    OUT current_lsn pg_lsn,
    OUT wal_bytes_delta bigint,
    OUT active_lock_waits int
)
RETURNS record
AS 'MODULE_PATHNAME', 'get_wal_health'
LANGUAGE C STRICT;

