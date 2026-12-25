extern "C" {
#include "postgres.h"
#include "fmgr.h"
#include "access/xlog.h"
#include "utils/pg_lsn.h"

PG_MODULE_MAGIC;

PG_FUNCTION_INFO_V1(get_wal_lsn);

Datum
get_wal_lsn(PG_FUNCTION_ARGS)
{
    XLogRecPtr lsn = GetXLogInsertRecPtr();
    PG_RETURN_LSN(lsn);
}
}
