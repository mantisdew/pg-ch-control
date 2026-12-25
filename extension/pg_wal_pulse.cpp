extern "C" {
#include "postgres.h"
#include "fmgr.h"
#include "funcapi.h"
#include "access/htup_details.h"
#include "access/xlog.h"
#include "storage/lock.h"
#include "utils/pg_lsn.h"

PG_MODULE_MAGIC;

PG_FUNCTION_INFO_V1(get_wal_lsn);
PG_FUNCTION_INFO_V1(get_wal_health);

// Tracks the previous LSN within the current backend session
static XLogRecPtr last_lsn = InvalidXLogRecPtr;

Datum
get_wal_lsn(PG_FUNCTION_ARGS)
{
    XLogRecPtr lsn = GetXLogInsertRecPtr();
    PG_RETURN_LSN(lsn);
}

Datum
get_wal_health(PG_FUNCTION_ARGS)
{
    TupleDesc tupdesc;
    Datum values[3];
    bool nulls[3] = {false, false, false};

    if (get_call_result_type(fcinfo, NULL, &tupdesc) != TYPEFUNC_COMPOSITE)
        ereport(ERROR,
                (errcode(ERRCODE_FEATURE_NOT_SUPPORTED),
                 errmsg("function returning record called in context that cannot accept type record")));

    tupdesc = BlessTupleDesc(tupdesc);

    // 1. Current LSN and WAL bytes generated since the last call
    XLogRecPtr current_lsn = GetXLogInsertRecPtr();
    int64 wal_bytes_delta = 0;

    if (last_lsn != InvalidXLogRecPtr && current_lsn >= last_lsn)
        wal_bytes_delta = (int64)(current_lsn - last_lsn);

    last_lsn = current_lsn;

    // 2. Count active lock waits directly from Postgres shared memory
    int32 active_lock_waits = 0;
    LockData *lock_data = GetLockStatusData();
    if (lock_data != NULL)
    {
        for (int i = 0; i < lock_data->nelements; i++)
        {
            if (lock_data->locks[i].waitLockMode != NoLock)
                active_lock_waits++;
        }
        if (lock_data->locks != NULL)
            pfree(lock_data->locks);
        pfree(lock_data);
    }

    // 3. Pack the 3 fields into a Postgres row (HeapTuple)
    values[0] = LSNGetDatum(current_lsn);
    values[1] = Int64GetDatum(wal_bytes_delta);
    values[2] = Int32GetDatum(active_lock_waits);

    HeapTuple tuple = heap_form_tuple(tupdesc, values, nulls);
    PG_RETURN_DATUM(HeapTupleGetDatum(tuple));
}
}

