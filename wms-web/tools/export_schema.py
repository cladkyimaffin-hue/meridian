#!/usr/bin/env python3
"""Выгрузка МЕТАДАННЫХ схемы MSSQL (LV_MERIDIAN) для документации и ИИ-помощников.

Что делает
  Читает только системный каталог (sys.tables, sys.columns, sys.foreign_keys, sys.objects ...).
  Данные бизнес-таблиц НЕ читаются. Определения (тексты) хранимых процедур и представлений
  НЕ выгружаются: это код вендора, в публичный репозиторий он не попадает.
  Ничего не пишет в базу: только SELECT к sys.*.

Два режима
  1) Полный (по умолчанию): CSV-файлы + SCHEMA-OVERVIEW.md в каталог --out.
  2) Тема: Markdown по выбранным таблицам, удобный для передачи ИИ как контекст модуля:
       python tools/export_schema.py --topic receipts --match "LV_Receipt*" --match "LV_ANT*"
     -> <out>/topics/receipts.md (колонки, PK, исходящие и входящие FK).

Подключение
  Переменные MSSQL_HOST, MSSQL_PORT, MSSQL_USER, MSSQL_PASSWORD, MSSQL_DB, MSSQL_TRUST_CERT
  берутся из окружения или из файла --env-file (формат KEY=VALUE).
  Файл с паролем хранить ВНЕ репозитория. Пароль нигде не печатается.
  Нужна учётная запись только на чтение. Если она sysadmin, скрипт предупредит.

Требования: Python 3.9+, pyodbc, ODBC Driver 18 for SQL Server.
"""
from __future__ import annotations

import argparse
import csv
import fnmatch
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_OUT = Path(__file__).resolve().parent.parent / "docs" / "db" / "generated"
ROUTINE_TYPES = "'P','FN','IF','TF'"

SQL_TABLES = """
SELECT s.name AS schema_name, t.name AS table_name,
       SUM(CASE WHEN p.index_id IN (0, 1) THEN p.rows ELSE 0 END) AS row_count
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
LEFT JOIN sys.partitions p ON p.object_id = t.object_id
WHERE t.is_ms_shipped = 0
GROUP BY s.name, t.name
ORDER BY s.name, t.name
"""

SQL_VIEWS = """
SELECT s.name AS schema_name, v.name AS view_name
FROM sys.views v
JOIN sys.schemas s ON s.schema_id = v.schema_id
WHERE v.is_ms_shipped = 0
ORDER BY s.name, v.name
"""

SQL_COLUMNS = """
SELECT s.name AS schema_name, o.name AS table_name, c.column_id, c.name AS column_name,
       ty.name AS type_name, c.max_length, c.precision, c.scale,
       c.is_nullable, c.is_identity, c.is_computed, c.collation_name
FROM sys.columns c
JOIN sys.objects o ON o.object_id = c.object_id
JOIN sys.schemas s ON s.schema_id = o.schema_id
JOIN sys.types ty ON ty.user_type_id = c.user_type_id
WHERE o.is_ms_shipped = 0 AND o.type = '{otype}'
ORDER BY s.name, o.name, c.column_id
"""

SQL_PK = """
SELECT s.name AS schema_name, t.name AS table_name, i.name AS pk_name,
       ic.key_ordinal, c.name AS column_name
FROM sys.indexes i
JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
JOIN sys.tables t ON t.object_id = i.object_id
JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE i.is_primary_key = 1
ORDER BY s.name, t.name, ic.key_ordinal
"""

SQL_FK = """
SELECT fk.name AS fk_name,
       ps.name AS parent_schema, pt.name AS parent_table, pc.name AS parent_column,
       rs.name AS ref_schema, rt.name AS ref_table, rc.name AS ref_column,
       fkc.constraint_column_id
FROM sys.foreign_keys fk
JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
JOIN sys.tables pt ON pt.object_id = fk.parent_object_id
JOIN sys.schemas ps ON ps.schema_id = pt.schema_id
JOIN sys.columns pc ON pc.object_id = fkc.parent_object_id AND pc.column_id = fkc.parent_column_id
JOIN sys.tables rt ON rt.object_id = fk.referenced_object_id
JOIN sys.schemas rs ON rs.schema_id = rt.schema_id
JOIN sys.columns rc ON rc.object_id = fkc.referenced_object_id AND rc.column_id = fkc.referenced_column_id
ORDER BY fk.name, fkc.constraint_column_id
"""

SQL_ROUTINES = f"""
SELECT s.name AS schema_name, o.name AS routine_name, o.type_desc,
       CONVERT(varchar(19), o.modify_date, 120) AS modify_date
FROM sys.objects o
JOIN sys.schemas s ON s.schema_id = o.schema_id
WHERE o.is_ms_shipped = 0 AND o.type IN ({ROUTINE_TYPES})
ORDER BY s.name, o.name
"""

SQL_PARAMS = f"""
SELECT s.name AS schema_name, o.name AS routine_name, p.parameter_id, p.name AS param_name,
       ty.name AS type_name, p.max_length, p.precision, p.scale, p.is_output
FROM sys.parameters p
JOIN sys.objects o ON o.object_id = p.object_id
JOIN sys.schemas s ON s.schema_id = o.schema_id
JOIN sys.types ty ON ty.user_type_id = p.user_type_id
WHERE o.is_ms_shipped = 0 AND o.type IN ({ROUTINE_TYPES}) AND p.parameter_id > 0
ORDER BY s.name, o.name, p.parameter_id
"""


# ---------------------------------------------------------------- подключение

def load_env_file(path: str) -> dict[str, str]:
    """Простой разбор KEY=VALUE (без зависимостей). Пустые строки и # игнорируются."""
    values: dict[str, str] = {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _esc(value: str) -> str:
    """Экранирование значения для строки подключения ODBC: {...}, '}' удваивается."""
    return "{" + value.replace("}", "}}") + "}"


def build_connection_string(cfg: dict[str, str]) -> str:
    missing = [k for k in ("MSSQL_HOST", "MSSQL_USER", "MSSQL_PASSWORD", "MSSQL_DB") if not cfg.get(k)]
    if missing:
        raise SystemExit("Не заданы переменные: " + ", ".join(missing))
    trust = "yes" if cfg.get("MSSQL_TRUST_CERT", "yes").lower() in ("yes", "true", "1") else "no"
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={cfg['MSSQL_HOST']},{cfg.get('MSSQL_PORT', '1433')};"
        f"DATABASE={cfg['MSSQL_DB']};UID={_esc(cfg['MSSQL_USER'])};PWD={_esc(cfg['MSSQL_PASSWORD'])};"
        f"Encrypt=yes;TrustServerCertificate={trust};"
    )


def connect(cfg: dict[str, str]):
    import pyodbc  # импорт здесь, чтобы тесты работали без драйвера

    conn = pyodbc.connect(build_connection_string(cfg), timeout=15, autocommit=True)
    conn.timeout = int(cfg.get("QUERY_TIMEOUT", "120"))
    return conn


def fetch(conn, sql: str) -> list[dict]:
    cur = conn.cursor()
    cur.execute(sql)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row)) for row in cur.fetchall()]


# ---------------------------------------------------------------- форматирование

def fmt_type(col: dict) -> str:
    t, ml, pr, sc = col["type_name"], col["max_length"], col["precision"], col["scale"]
    if t in ("varchar", "char", "varbinary", "binary"):
        return f"{t}({'max' if ml == -1 else ml})"
    if t in ("nvarchar", "nchar"):  # max_length в байтах
        return f"{t}({'max' if ml == -1 else ml // 2})"
    if t in ("decimal", "numeric"):
        return f"{t}({pr},{sc})"
    return t


def module_prefix(name: str) -> str:
    return name.split("_", 1)[0] if "_" in name else "(без префикса)"


def qname(schema: str, name: str) -> str:
    return f"{schema}.{name}"


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def md_escape(text: str) -> str:
    return text.replace("|", "\\|")


# ---------------------------------------------------------------- сборка документов

def build_overview(tables: list[dict], views: list[dict], routines: list[dict], fks: list[dict]) -> str:
    stats: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # таблиц, непустых, строк
    for t in tables:
        s = stats[module_prefix(t["table_name"])]
        s[0] += 1
        s[1] += 1 if (t["row_count"] or 0) > 0 else 0
        s[2] += int(t["row_count"] or 0)
    view_prefixes = Counter(module_prefix(v["view_name"]) for v in views)
    routine_types = Counter(r["type_desc"] for r in routines)
    fk_count = len({f["fk_name"] for f in fks})

    lines = [
        "# SCHEMA-OVERVIEW (создано tools/export_schema.py)",
        "",
        "Файл создан автоматически из системного каталога SQL Server. Данные таблиц не читались, "
        "тексты процедур и представлений не выгружались. Не править вручную: перезапустите скрипт.",
        "",
        "| Показатель | Значение |",
        "|---|---|",
        f"| Таблиц | {len(tables)} |",
        f"| Таблиц с данными | {sum(1 for t in tables if (t['row_count'] or 0) > 0)} |",
        f"| Представлений | {len(views)} |",
        f"| Хранимых процедур и функций | {len(routines)} ({', '.join(f'{k}: {v}' for k, v in sorted(routine_types.items()))}) |",
        f"| Внешних ключей | {fk_count} |",
        "",
        "## Таблицы по префиксам",
        "",
        "| Префикс | Таблиц | С данными | Всего строк |",
        "|---|---|---|---|",
    ]
    for prefix, (cnt, nonempty, rows) in sorted(stats.items(), key=lambda kv: -kv[1][0]):
        lines.append(f"| `{prefix}` | {cnt} | {nonempty} | {rows} |")
    lines += ["", "## Представления по префиксам", "", "| Префикс | Представлений |", "|---|---|"]
    for prefix, cnt in view_prefixes.most_common():
        lines.append(f"| `{prefix}` | {cnt} |")
    lines.append("")
    return "\n".join(lines)


def build_topic(
    title: str,
    patterns: list[str],
    tables: list[dict],
    columns: list[dict],
    pks: list[dict],
    fks: list[dict],
    skip_empty: bool,
) -> str:
    def matches(name: str) -> bool:
        return any(fnmatch.fnmatchcase(name.upper(), p.upper()) for p in patterns)

    selected = [
        t for t in tables
        if matches(t["table_name"]) and (not skip_empty or (t["row_count"] or 0) > 0)
    ]
    cols_by_table: dict[tuple, list[dict]] = defaultdict(list)
    for c in columns:
        cols_by_table[(c["schema_name"], c["table_name"])].append(c)
    pk_by_table: dict[tuple, list[str]] = defaultdict(list)
    for p in pks:
        pk_by_table[(p["schema_name"], p["table_name"])].append(p["column_name"])
    out_fk: dict[tuple, list[str]] = defaultdict(list)
    in_fk: dict[tuple, list[str]] = defaultdict(list)
    grouped: dict[str, list[dict]] = defaultdict(list)
    for f in fks:
        grouped[f["fk_name"]].append(f)
    for rows in grouped.values():
        first = rows[0]
        parent = (first["parent_schema"], first["parent_table"])
        ref = (first["ref_schema"], first["ref_table"])
        pcols = ", ".join(r["parent_column"] for r in rows)
        rcols = ", ".join(r["ref_column"] for r in rows)
        out_fk[parent].append(f"`{pcols}` → `{qname(*ref)}`(`{rcols}`)")
        in_fk[ref].append(f"`{qname(*parent)}`(`{pcols}`) → `{rcols}`")

    lines = [
        f"# Тема: {title} (создано tools/export_schema.py)",
        "",
        f"Шаблоны имён: {', '.join(f'`{p}`' for p in patterns)}. "
        f"Таблиц: {len(selected)}. Данные не читались; только структура.",
        "",
    ]
    for t in selected:
        key = (t["schema_name"], t["table_name"])
        pk = pk_by_table.get(key)
        lines += [
            f"## {qname(*key)}",
            "",
            f"Строк (оценка по sys.partitions): {int(t['row_count'] or 0)}. "
            f"Первичный ключ: {', '.join(f'`{c}`' for c in pk) if pk else '**нет**'}.",
            "",
            "| Колонка | Тип | NULL | Примечание |",
            "|---|---|---|---|",
        ]
        for c in cols_by_table.get(key, []):
            notes = []
            if c["is_identity"]:
                notes.append("identity")
            if c["is_computed"]:
                notes.append("вычисляемая")
            lines.append(
                f"| `{c['column_name']}` | {fmt_type(c)} | {'да' if c['is_nullable'] else 'нет'} | {md_escape(', '.join(notes))} |"
            )
        if out_fk.get(key):
            lines += ["", "Ссылается на:"] + [f"- {x}" for x in sorted(out_fk[key])]
        if in_fk.get(key):
            lines += ["", "На неё ссылаются:"] + [f"- {x}" for x in sorted(in_fk[key])]
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- main

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Выгрузка метаданных схемы MSSQL (только чтение каталога).")
    ap.add_argument("--env-file", help="файл KEY=VALUE с MSSQL_* (хранить вне репозитория)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"каталог вывода (по умолчанию {DEFAULT_OUT})")
    ap.add_argument("--include-views", action="store_true", help="добавить колонки представлений (файл view_columns.csv)")
    ap.add_argument("--topic", help="режим темы: имя файла топика, например receipts")
    ap.add_argument("--match", action="append", default=[], help="шаблон имени таблицы для темы, можно повторять: 'LV_Receipt*'")
    ap.add_argument("--skip-empty", action="store_true", help="в теме пропускать пустые таблицы")
    args = ap.parse_args(argv)
    if args.topic and not args.match:
        ap.error("для --topic нужен хотя бы один --match")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cfg = dict(os.environ)
    if args.env_file:
        cfg.update(load_env_file(args.env_file))
    conn = connect(cfg)

    sysadmin = fetch(conn, "SELECT IS_SRVROLEMEMBER('sysadmin') AS v")[0]["v"]
    if sysadmin == 1:
        print("ВНИМАНИЕ: учётная запись состоит в sysadmin. Используйте запись только на чтение.", file=sys.stderr)

    tables = fetch(conn, SQL_TABLES)
    columns = fetch(conn, SQL_COLUMNS.format(otype="U"))
    pks = fetch(conn, SQL_PK)
    fks = fetch(conn, SQL_FK)

    if args.topic:
        text = build_topic(args.topic, args.match, tables, columns, pks, fks, args.skip_empty)
        target = args.out / "topics" / f"{args.topic}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"Записано: {target}")
        return 0

    views = fetch(conn, SQL_VIEWS)
    routines = fetch(conn, SQL_ROUTINES)
    params = fetch(conn, SQL_PARAMS)

    for row in columns:
        row["type_full"] = fmt_type(row)
    write_csv(args.out / "tables.csv", tables, ["schema_name", "table_name", "row_count"])
    write_csv(args.out / "columns.csv", columns,
              ["schema_name", "table_name", "column_id", "column_name", "type_full",
               "is_nullable", "is_identity", "is_computed", "collation_name"])
    write_csv(args.out / "primary_keys.csv", pks, ["schema_name", "table_name", "pk_name", "key_ordinal", "column_name"])
    write_csv(args.out / "foreign_keys.csv", fks,
              ["fk_name", "parent_schema", "parent_table", "parent_column",
               "ref_schema", "ref_table", "ref_column", "constraint_column_id"])
    write_csv(args.out / "views.csv", views, ["schema_name", "view_name"])
    write_csv(args.out / "routines.csv", routines, ["schema_name", "routine_name", "type_desc", "modify_date"])
    for row in params:
        row["type_full"] = fmt_type(row)
    write_csv(args.out / "routine_parameters.csv", params,
              ["schema_name", "routine_name", "parameter_id", "param_name", "type_full", "is_output"])
    if args.include_views:
        vcols = fetch(conn, SQL_COLUMNS.format(otype="V"))
        for row in vcols:
            row["type_full"] = fmt_type(row)
        write_csv(args.out / "view_columns.csv", vcols,
                  ["schema_name", "table_name", "column_id", "column_name", "type_full", "is_nullable"])
    (args.out / "SCHEMA-OVERVIEW.md").write_text(build_overview(tables, views, routines, fks), encoding="utf-8")
    print(f"Записано в {args.out}: таблиц {len(tables)}, колонок {len(columns)}, FK {len({f['fk_name'] for f in fks})}, "
          f"процедур и функций {len(routines)}, представлений {len(views)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
