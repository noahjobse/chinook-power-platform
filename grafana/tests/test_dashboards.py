"""Static and live checks on the provisioned dashboards (grafana/dashboards/*.json)."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

DASH_DIR = ROOT / "grafana/dashboards"
DATASOURCE = ROOT / "grafana/provisioning/datasources/chinook-postgres.yaml"
DASHBOARDS = sorted(DASH_DIR.glob("*.json"))

# Values a viewer could pick, as Grafana interpolates them into the SQL.
VARIABLES = {
    "$wholesale_price": "50",
    "$segment": "'RES','SML_COMM'",
    "$plan_type": "'FIXED','FLOATING'",
}
TIME_FILTER = re.compile(r"\$__timeFilter\(([^)]+)\)")


def _panels():
    for path in DASHBOARDS:
        for panel in json.loads(path.read_text())["panels"]:
            for target in panel.get("targets", []):
                yield pytest.param(panel, target, id=f"{path.stem}:{panel['title']}")


def _interpolate(sql: str) -> str:
    sql = TIME_FILTER.sub(r"\1 BETWEEN '2024-01-01T00:00:00Z' AND '2025-12-31T23:59:59Z'", sql)
    for name, value in VARIABLES.items():
        sql = sql.replace(name, value)
    return sql


def test_dashboards_exist_with_unique_uids():
    uids = [json.loads(p.read_text())["uid"] for p in DASHBOARDS]
    assert sorted(uids) == ["chinook-exposure", "chinook-margin"]


def test_every_query_uses_the_provisioned_datasource():
    text = DATASOURCE.read_text()
    ds = {k: re.search(rf"^\s+{k}: (\S+)$", text, re.M).group(1) for k in ("uid", "type")}
    for path in DASHBOARDS:
        d = json.loads(path.read_text())
        for panel in d["panels"]:
            for t in panel.get("targets", []):
                assert t["datasource"]["uid"] == ds["uid"], (path.name, panel["title"])
                assert t["datasource"]["type"] == ds["type"], (path.name, panel["title"])


def test_dashboard_variables_are_all_defined():
    for path in DASHBOARDS:
        d = json.loads(path.read_text())
        defined = {v["name"] for v in d["templating"]["list"]}
        for panel in d["panels"]:
            for t in panel.get("targets", []):
                used = set(re.findall(r"\$(\w+)", t["rawSql"])) - {"__timeFilter"}
                assert used <= defined, (path.name, panel["title"], used - defined)


@pytest.mark.parametrize("panel,target", list(_panels()))
def test_panel_query_runs_read_only(dash, panel, target):
    sql = _interpolate(target["rawSql"])
    assert "$" not in sql, f"unresolved variable in {panel['title']}"
    dash.cur.execute("SAVEPOINT panel")
    dash.cur.execute("SET LOCAL transaction_read_only = on")  # Grafana's login is read-only too
    dash.cur.execute(sql)
    cols = [c.name for c in dash.cur.description]
    rows = dash.cur.fetchall()
    dash.cur.execute("ROLLBACK TO SAVEPOINT panel")
    if target["format"] == "time_series":
        assert cols[0] == "time", panel["title"]
    if panel["type"] in ("stat",):
        assert len(rows) == 1 and len(cols) == 1, panel["title"]
    x_field = panel.get("options", {}).get("xField")
    if x_field:
        assert x_field in cols, panel["title"]
