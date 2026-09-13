import psycopg
import pytest


def _seed_one_meter(cur):
    cur.execute("INSERT INTO customer (legal_name) VALUES ('t') RETURNING customer_id")
    cid = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO site (customer_id, segment_code, street, city, postal_code) "
        "VALUES (%s, 'RES', 'x', 'Calgary', 'T2X 1X1') RETURNING site_id",
        (cid,),
    )
    sid = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO meter (site_id, meter_serial, install_date) "
        "VALUES (%s, 'SERIAL-TEST', '2024-01-01') RETURNING meter_id",
        (sid,),
    )
    return cur.fetchone()[0]


def test_meter_reading_is_partitioned(cur):
    cur.execute("SELECT relkind FROM pg_class WHERE relname='meter_reading'")
    assert cur.fetchone()[0] == "p"  # 'p' = partitioned table


def test_brin_time_index_exists(cur):
    cur.execute(
        "SELECT indexname FROM pg_indexes WHERE tablename='meter_reading' AND indexname='idx_meter_reading_ts'"
    )
    assert cur.fetchone() is not None


def test_reading_routes_to_correct_month_partition(cur):
    mid = _seed_one_meter(cur)
    cur.execute(
        "INSERT INTO meter_reading (meter_id, reading_ts, consumption_mwh) "
        "VALUES (%s, '2024-03-15 10:00+00', 0.5)",
        (mid,),
    )
    cur.execute("SELECT tableoid::regclass::text FROM meter_reading WHERE meter_id=%s", (mid,))
    assert cur.fetchone()[0] == "meter_reading_2024_03"


def test_reading_outside_partition_range_fails(cur):
    mid = _seed_one_meter(cur)
    with pytest.raises(psycopg.Error) as exc:
        cur.execute(
            "INSERT INTO meter_reading (meter_id, reading_ts, consumption_mwh) "
            "VALUES (%s, '2030-01-01 00:00+00', 0.5)",
            (mid,),
        )
    assert "partition" in str(exc.value).lower()


def test_negative_consumption_rejected(cur):
    mid = _seed_one_meter(cur)
    with pytest.raises(psycopg.errors.CheckViolation):
        cur.execute(
            "INSERT INTO meter_reading (meter_id, reading_ts, consumption_mwh) "
            "VALUES (%s, '2024-02-01 00:00+00', -0.1)",
            (mid,),
        )
