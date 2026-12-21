"""PostgreSQL persistence and the collection-style async API.

The collection-style API lets existing terminal services use PostgreSQL
without a simultaneous rewrite of every strategy module.
"""
from __future__ import annotations

import hashlib
import asyncio
import copy
import json
import math
import os
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Iterable

try:
    import asyncpg
except Exception:  # pragma: no cover - optional dependency at import time
    asyncpg = None  # type: ignore


_pool: Any | None = None
_last_error: str | None = None
_schema_ready = False
_MISSING = object()
READ_BATCH_SIZE = 32
_read_stats = {"reads": 0, "streamed_reads": 0, "sql_filtered_reads": 0, "fallback_reads": 0, "rows_examined": 0}


def _sql_filter(query: dict[str, Any], params: list[Any]) -> tuple[str, bool]:
    import re
    initial = len(params)
    sql, exact = _sql_filter_inner(query, params)
    used = sorted({int(value) for value in re.findall(r"\$(\d+)", sql) if int(value) > initial})
    mapping = {old: initial + offset + 1 for offset, old in enumerate(used)}
    values = [params[index - 1] for index in used]
    del params[initial:]
    params.extend(values)
    return re.sub(r"\$(\d+)", lambda match: f"${mapping.get(int(match[1]), int(match[1]))}", sql), exact


def _sql_filter_inner(query: dict[str, Any], params: list[Any]) -> tuple[str, bool]:
    """Compile exact supported predicates; unsupported clauses are supersets.

    Python remains the final matcher. Numeric equality/ranges deliberately stay
    in Python because its bool/float/int equivalence differs from JSONB.
    """
    def bind(value):
        params.append(value)
        return f"${len(params)}"

    def equal(expression, expected, parts):
        if expected is None:
            return f"({expression} is null or {expression} = 'null'::jsonb or {expression} @> '[null]'::jsonb)", True
        if isinstance(expected, str):
            scalar = bind(json.dumps(expected))
            array = bind(json.dumps([expected]))
            # Extracted-path comparisons cannot use the root payload GIN index.
            # Add an indexable necessary condition, retaining the original exact
            # comparison for array/nested-path semantics and negated predicates.
            scalar_doc, array_doc = expected, [expected]
            for part in reversed(parts):
                scalar_doc, array_doc = {part: scalar_doc}, {part: array_doc}
            scalar_root = bind(json.dumps(scalar_doc))
            array_root = bind(json.dumps(array_doc))
            indexed = f"(payload @> {scalar_root}::jsonb or payload @> {array_root}::jsonb)"
            original = f"({expression} = {scalar}::jsonb or (jsonb_typeof({expression}) = 'array' and {expression} @> {array}::jsonb))"
            return f"({indexed} and {original})", True
        return "true", False

    clauses, exact = [], True
    for key, condition in query.items():
        if key in {"$and", "$or"}:
            children = [_sql_filter_inner(child, params) for child in condition]
            join = " and " if key == "$and" else " or "
            clauses.append("(" + join.join(sql for sql, _ in children) + ")" if children else ("true" if key == "$and" else "false"))
            exact = exact and all(ok for _, ok in children)
            continue
        if key.startswith("$"):
            exact = False
            continue
        parts = key.split(".")
        path = bind(parts)
        expression = f"(payload #> {path}::text[])"
        if not isinstance(condition, dict) or not any(str(k).startswith("$") for k in condition):
            sql, ok = equal(expression, condition, parts)
            clauses.append(sql)
            exact = exact and ok
            continue
        for operator, expected in condition.items():
            ok = True
            if operator == "$exists":
                sql = f"{expression} is {'not ' if expected else ''}null"
            elif operator in {"$in", "$nin"}:
                children = [equal(expression, value, parts) for value in expected]
                ok = all(known for _, known in children)
                sql = "(" + " or ".join(s for s, _ in children) + ")" if children else "false"
                if operator == "$nin":
                    sql = f"not coalesce({sql}, false)" if ok else "true"
            elif operator == "$ne":
                sql, ok = equal(expression, expected, parts)
                sql = f"not coalesce({sql}, false)" if ok else "true"
            elif operator in {"$gt", "$gte", "$lt", "$lte"} and isinstance(expected, str):
                symbol = {"$gt": ">", "$gte": ">=", "$lt": "<", "$lte": "<="}[operator]
                value = bind(expected)
                sql = f"(jsonb_typeof({expression}) = 'string' and ({expression} #>> '{{}}') collate \"C\" {symbol} {value}::text collate \"C\")"
            else:
                sql, ok = "true", False
            clauses.append(sql)
            exact = exact and ok
    return " and ".join(f"({sql})" for sql in clauses) or "true", exact

# These collections are current-state telemetry. Their snapshots remain
# durable, but retaining a full immutable event for every heartbeat/quote
# update has no decision or reconstruction value and was the primary source
# of PostgreSQL growth on the VPS.
SNAPSHOT_ONLY_UPDATE_COLLECTIONS = frozenset({
    "bot_state",
    "price_cache",
    "public_trade_learning",
})

# Trade lifecycle events stay in the journal. These fields only express that
# a poll occurred, not that a position, order, or protective level changed.
TF_TRADE_EVENT_NOISE_FIELDS = frozenset({
    "pm_last_ratchet_check",
    "last_checked_at",
    "last_quote_at",
    "last_reconciled_at",
    "updated_at",
})


class PostgresResult:
    def __init__(self, **values: Any):
        self.__dict__.update(values)


def _path_get(doc: dict[str, Any], path: str, default: Any = None) -> Any:
    value: Any = doc
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return default
        value = value[part]
    return value


def _path_set(doc: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    target = doc
    for part in parts[:-1]:
        current = target.get(part)
        if not isinstance(current, dict):
            current = {}
            target[part] = current
        target = current
    target[parts[-1]] = value


def _path_delete(doc: dict[str, Any], path: str) -> None:
    parts = path.split(".")
    target: Any = doc
    for part in parts[:-1]:
        if not isinstance(target, dict):
            return
        target = target.get(part)
    if isinstance(target, dict):
        target.pop(parts[-1], None)


def _value_equal(actual: Any, expected: Any) -> bool:
    if isinstance(actual, list) and not isinstance(expected, list):
        return expected in actual
    return actual == expected


def _match_value(actual: Any, condition: Any, *, exists: bool = True) -> bool:
    if not isinstance(condition, dict) or not any(str(k).startswith("$") for k in condition):
        return _value_equal(actual, condition)
    for op, expected in condition.items():
        if op == "$exists":
            if bool(expected) != exists:
                return False
        elif op == "$in":
            values = actual if isinstance(actual, list) else [actual]
            if not any(any(_value_equal(v, e) for e in expected) for v in values):
                return False
        elif op == "$nin":
            values = actual if isinstance(actual, list) else [actual]
            if any(any(_value_equal(v, e) for e in expected) for v in values):
                return False
        elif op == "$ne":
            if _value_equal(actual, expected):
                return False
        elif op in {"$gt", "$gte", "$lt", "$lte"}:
            if actual is None:
                return False
            try:
                if op == "$gt" and not actual > expected: return False
                if op == "$gte" and not actual >= expected: return False
                if op == "$lt" and not actual < expected: return False
                if op == "$lte" and not actual <= expected: return False
            except TypeError:
                return False
        elif op == "$regex":
            import re
            if actual is None or re.search(str(expected), str(actual)) is None:
                return False
        elif op == "$elemMatch":
            if not isinstance(actual, list) or not any(_matches(item, expected) if isinstance(item, dict) else _match_value(item, expected) for item in actual):
                return False
        else:
            return False
    return True


def _matches(doc: dict[str, Any], query: dict[str, Any] | None) -> bool:
    if not query:
        return True
    for key, condition in query.items():
        if key == "$or":
            if not any(_matches(doc, item) for item in condition):
                return False
        elif key == "$and":
            if not all(_matches(doc, item) for item in condition):
                return False
        else:
            actual = _path_get(doc, key, _MISSING)
            if not _match_value(None if actual is _MISSING else actual, condition, exists=actual is not _MISSING):
                return False
    return True


def _project(doc: dict[str, Any], projection: dict[str, Any] | None) -> dict[str, Any]:
    if not projection:
        return dict(doc)
    include = {k for k, v in projection.items() if v and k != "_id"}
    exclude = {k for k, v in projection.items() if not v}
    if include:
        out: dict[str, Any] = {}
        for key in include:
            value = _path_get(doc, key, _MISSING)
            if value is not _MISSING:
                _path_set(out, key, value)
        if projection.get("_id", 1) and "_id" in doc:
            out["_id"] = doc["_id"]
        return out
    out = dict(doc)
    for key in exclude:
        _path_delete(out, key)
    return out


def _decode_payload(row: Any) -> Any:
    payload = row["payload"]
    return json.loads(payload) if isinstance(payload, str) else payload


class PostgresCursor:
    def __init__(self, collection: "PostgresCollection", query: dict[str, Any] | None, projection: dict[str, Any] | None):
        self.collection, self.query, self.projection = collection, query or {}, projection
        self._sort: list[tuple[str, int]] = []
        self._limit: int | None = None
        self._skip = 0

    def sort(self, key_or_list: Any, direction: int | None = None):
        self._sort = [(key_or_list, direction or 1)] if isinstance(key_or_list, str) else list(key_or_list)
        return self

    def limit(self, value: int):
        self._limit = value
        return self

    def skip(self, value: int):
        self._skip = value
        return self

    def allow_disk_use(self, _value: bool = True):
        # Mongo compatibility no-op. PostgreSQL reads are already backed by the
        # collection snapshot table, but legacy services still chain this call.
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        requested_limit = self._limit
        if length is not None:
            requested_limit = min(requested_limit, length) if requested_limit is not None else length
        rows, sql_windowed = await self.collection._read(
            self.query,
            sort=self._sort,
            limit=requested_limit,
            skip=self._skip,
        )
        if not sql_windowed:
            for key, direction in reversed(self._sort):
                rows.sort(key=lambda row: (_path_get(row, key) is None, _path_get(row, key)), reverse=direction < 0)
            rows = rows[self._skip:]
            if self._limit is not None:
                rows = rows[:self._limit]
            if length is not None:
                rows = rows[:length]
        return [_project(row, self.projection) for row in rows]

    def __aiter__(self):
        async def gen():
            if self._sort:
                for row in await self.to_list(None):
                    yield row
            else:
                skipped, emitted = 0, 0
                if self._limit == 0:
                    return
                stream = self.collection._iter_read(self.query)
                try:
                    async for row in stream:
                        if skipped < self._skip:
                            skipped += 1
                            continue
                        yield _project(row, self.projection)
                        emitted += 1
                        if self._limit is not None and emitted >= self._limit:
                            break
                finally:
                    await stream.aclose()
        return gen()


def _aggregate_expression(doc: dict[str, Any], expression: Any) -> Any:
    if isinstance(expression, str) and expression.startswith("$"):
        return _path_get(doc, expression[1:])
    return expression


def _accumulate_group(grouped, row, spec):
    group_id = _aggregate_expression(row, spec.get("_id"))
    serialized_id = json.dumps(normalize_json(group_id), sort_keys=True, default=_json_default)
    bucket = grouped.setdefault(serialized_id, {"_id": group_id, "__seen": set()})
    for field, accumulator in spec.items():
        if field == "_id" or not isinstance(accumulator, dict) or len(accumulator) != 1:
            continue
        operator, expression = next(iter(accumulator.items()))
        value = _aggregate_expression(row, expression)
        if operator == "$sum":
            bucket[field] = (bucket.get(field) or 0) + (_num_for_aggregate(value) if expression != 1 else 1)
        elif operator == "$first" and field not in bucket:
            bucket[field] = value
        elif operator == "$last":
            bucket[field] = value
        elif operator == "$max":
            if field not in bucket or (value is not None and (bucket[field] is None or value > bucket[field])):
                bucket[field] = value
        elif operator == "$min":
            if field not in bucket or (value is not None and (bucket[field] is None or value < bucket[field])):
                bucket[field] = value
        elif operator == "$push":
            bucket.setdefault(field, []).append(value)
        elif operator == "$addToSet":
            marker = json.dumps(normalize_json(value), sort_keys=True, default=_json_default)
            seen_key = f"{field}:{marker}"
            if seen_key not in bucket["__seen"]:
                bucket["__seen"].add(seen_key)
                bucket.setdefault(field, []).append(value)


def _group_results(grouped):
    return [{key: value for key, value in row.items() if key != "__seen"} for row in grouped.values()]


class PostgresAggregateCursor:
    """Small, explicit aggregation subset used by remaining terminal code."""
    def __init__(self, collection: "PostgresCollection", pipeline: list[dict[str, Any]]):
        self.collection = collection
        self.pipeline = pipeline

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        pipeline = list(self.pipeline)
        # Filtering before materialization avoids retaining unrelated history.
        query = {}
        while pipeline and "$match" in pipeline[0]:
            match = pipeline.pop(0)["$match"]
            query = {"$and": [query, match]} if query else match
        if pipeline and "$group" in pipeline[0] and hasattr(self.collection, "_iter_read"):
            grouped = {}
            spec = pipeline.pop(0)["$group"]
            async for row in self.collection._iter_read(query):
                _accumulate_group(grouped, row, spec)
            rows = _group_results(grouped)
        else:
            rows, _ = await self.collection._read(query)
        for stage in pipeline:
            if "$match" in stage:
                rows = [row for row in rows if _matches(row, stage["$match"])]
            elif "$sort" in stage:
                for key, direction in reversed(list(stage["$sort"].items())):
                    rows.sort(key=lambda row: (_path_get(row, key) is None, _path_get(row, key)), reverse=direction < 0)
            elif "$skip" in stage:
                rows = rows[max(0, int(stage["$skip"])):]
            elif "$limit" in stage:
                rows = rows[:max(0, int(stage["$limit"]))]
            elif "$project" in stage:
                spec = stage["$project"]
                projected: list[dict[str, Any]] = []
                for row in rows:
                    out: dict[str, Any] = {}
                    for key, expression in spec.items():
                        if expression in (0, False):
                            continue
                        if expression in (1, True):
                            value = _path_get(row, key, _MISSING)
                        else:
                            value = _aggregate_expression(row, expression)
                        if value is not _MISSING:
                            _path_set(out, key, value)
                    projected.append(out)
                rows = projected
            elif "$group" in stage:
                spec = stage["$group"]
                grouped: dict[str, dict[str, Any]] = {}
                for row in rows:
                    _accumulate_group(grouped, row, spec)
                rows = _group_results(grouped)
        return rows[:length] if length is not None else rows

    def __aiter__(self):
        async def gen():
            for row in await self.to_list(None):
                yield row
        return gen()


def _num_for_aggregate(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


class PostgresCollection:
    def __init__(self, name: str):
        self.name = name

    async def _read(
        self,
        query: dict[str, Any] | None = None,
        *,
        sort: list[tuple[str, int]] | None = None,
        limit: int | None = None,
        skip: int = 0,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Filter in SQL, stream fallback rows, and preserve Python matching."""
        if not await init_schema() or _pool is None:
            raise RuntimeError(_last_error or "Postgres is unavailable")
        params: list[Any] = [self.name]
        predicate, sql_exact = _sql_filter(query or {}, params)
        temporal_keys = {
            "ts", "created_at", "updated_at", "finished_at", "started_at",
            "generated_at", "submitted_at", "scanned_at", "snapshot_at",
            "run_at", "last_synced_at", "closed_at", "checked_at", "decision_at",
            "observed_at", "resolved_at", "last_attempt_at", "filled_at",
        }
        sql_sort = sort[0] if sort and len(sort) == 1 and sort[0][0] in temporal_keys else None
        use_window = sql_exact and limit is not None and limit >= 0 and (not sort or sql_sort is not None)
        _read_stats["reads"] += 1
        if use_window:
            async with _pool.acquire() as conn:
                where = f"collection=$1 and ({predicate})"
                order = ""
                if sql_sort:
                    params.append(sql_sort[0])
                    direction = "DESC" if sql_sort[1] < 0 else "ASC"
                    order = f" order by payload #>> string_to_array(${len(params)}, '.') {direction} nulls last"
                params.extend([max(0, int(skip)), int(limit)])
                rows = await conn.fetch(
                    f"select payload from cc_collection_snapshots where {where}{order} offset ${len(params) - 1} limit ${len(params)}",
                    *params,
                )
            return [payload for row in rows if isinstance(payload := _decode_payload(row), dict) and _matches(payload, query)], True
        documents = []
        skipped = 0
        if limit == 0:
            return [], True
        window = skip + limit if sort and limit is not None and limit > 0 else None

        def trim_sorted():
            for key, direction in reversed(sort or []):
                documents.sort(key=lambda row: (_path_get(row, key) is None, _path_get(row, key)), reverse=direction < 0)
            if window is not None:
                del documents[window:]

        stream = self._iter_read(query)
        try:
            async for payload in stream:
                if not sort and skipped < skip:
                    skipped += 1
                    continue
                documents.append(payload)
                if window is not None and len(documents) >= window + READ_BATCH_SIZE:
                    trim_sorted()
                if not sort and limit is not None and len(documents) >= limit:
                    break
        finally:
            await stream.aclose()
        if window is not None:
            trim_sorted()
            return documents[skip:], True
        # Unsorted fallback windows were applied after the final matcher.
        return documents, not bool(sort)

    async def _iter_read(self, query: dict[str, Any] | None = None):
        if not await init_schema() or _pool is None:
            raise RuntimeError(_last_error or "Postgres is unavailable")
        params = [self.name]
        predicate, exact = _sql_filter(query or {}, params)
        _read_stats["streamed_reads"] += 1
        _read_stats["sql_filtered_reads" if predicate != "true" else "fallback_reads"] += 1
        sql = f"select payload from cc_collection_snapshots where collection=$1 and ({predicate})"
        # Release the connection before yielding: consumers often write inside
        # async iteration, which would deadlock the small pool with held cursors.
        # Keyset paging never revisits a key and bounds each decoded batch.
        last_key = None
        while True:
            page_params = list(params)
            key_filter = ""
            if last_key is not None:
                page_params.append(last_key)
                key_filter = f" and doc_key > ${len(page_params)}::text"
            async with _pool.acquire() as conn:
                rows = await conn.fetch(sql.replace("select payload", "select doc_key, payload") + key_filter + f" order by doc_key limit {READ_BATCH_SIZE}", *page_params)
            if not rows:
                break
            last_key = rows[-1]["doc_key"]
            for row in rows:
                _read_stats["rows_examined"] += 1
                payload = _decode_payload(row)
                if isinstance(payload, dict) and _matches(payload, query):
                    yield payload
            if len(rows) < READ_BATCH_SIZE:
                break
            await asyncio.sleep(0)

    def find(self, query: dict[str, Any] | None = None, projection: dict[str, Any] | None = None, **kwargs: Any) -> PostgresCursor:
        return PostgresCursor(self, query, projection)

    async def find_one(self, query: dict[str, Any] | None = None, projection: dict[str, Any] | None = None, sort: Any = None, **kwargs: Any) -> dict[str, Any] | None:
        cursor = self.find(query, projection)
        if sort:
            cursor.sort(sort)
        rows = await cursor.to_list(1)
        return rows[0] if rows else None

    async def insert_one(self, doc: dict[str, Any]) -> PostgresResult:
        global _last_error
        clean = normalize_json(doc)
        key = doc_key(self.name, clean)
        if not await init_schema() or _pool is None:
            raise RuntimeError(_last_error or "Postgres insert failed")
        try:
            async with _pool.acquire() as conn:
                result = await conn.execute(
                    """
                    insert into cc_collection_snapshots(collection, doc_key, payload, updated_at)
                    values($1, $2, $3::jsonb, now())
                    on conflict(collection, doc_key) do nothing
                    """,
                    self.name, key, json.dumps(clean, default=_json_default),
                )
            if not result.endswith("1"):
                return PostgresResult(inserted_id=None, duplicate=True)
            await write_event(self.name, clean, natural_key=key, event_type="insert")
            return PostgresResult(inserted_id=clean.get("_id", key), duplicate=False)
        except Exception as exc:
            _last_error = str(exc)[:500]
            raise RuntimeError(_last_error) from exc

    async def insert_many(self, docs: Iterable[dict[str, Any]]) -> PostgresResult:
        ids = []
        for doc in docs:
            result = await self.insert_one(doc)
            ids.append(result.inserted_id)
        return PostgresResult(inserted_ids=ids)

    @staticmethod
    def _apply_update(existing: dict[str, Any], update: dict[str, Any], *, inserted: bool) -> None:
        for op, values in update.items():
            if op == "$set" or (op == "$setOnInsert" and inserted):
                for key, value in values.items(): _path_set(existing, key, normalize_json(value))
            elif op == "$unset":
                for key in values: _path_delete(existing, key)
            elif op == "$inc":
                for key, value in values.items(): _path_set(existing, key, (_path_get(existing, key, 0) or 0) + value)
            elif op in {"$max", "$min"}:
                for key, value in values.items():
                    old = _path_get(existing, key)
                    if old is None or (op == "$max" and value > old) or (op == "$min" and value < old): _path_set(existing, key, value)
            elif op in {"$push", "$addToSet"}:
                for key, value in values.items():
                    arr = list(_path_get(existing, key, []) or [])
                    additions = value.get("$each", []) if isinstance(value, dict) and "$each" in value else [value]
                    for item in additions:
                        if op == "$push" or item not in arr: arr.append(item)
                    _path_set(existing, key, arr)

    async def _persist_trade_locked(self, existing, update, *, query=None) -> PostgresResult:
        """Serialize existing trade-row updates; reapply against the locked row.

        The JSONB compatibility layer previously read and replaced a whole
        document, allowing delayed reconciliation to erase a concurrent
        ratchet maximum. Scope this transaction to existing tf_trades rows.
        It never claims a missing or no-longer-matching row was updated.
        """
        global _last_error
        if not await init_schema() or _pool is None:
            raise RuntimeError(_last_error or "Postgres trade update failed")
        key = doc_key(self.name, existing)
        try:
            async with _pool.acquire() as conn, conn.transaction():
                row = await conn.fetchrow(
                    "select payload from cc_collection_snapshots where collection=$1 and doc_key=$2 for update",
                    self.name, key,
                )
                if row is None:
                    return PostgresResult(matched_count=0, modified_count=0, upserted_id=None)
                latest = row["payload"]
                if isinstance(latest, str):
                    latest = json.loads(latest)
                if not isinstance(latest, dict) or not _matches(latest, query):
                    return PostgresResult(matched_count=0, modified_count=0, upserted_id=None)
                if doc_key(self.name, latest) != key:
                    raise RuntimeError("Trade row identity changed")
                updated = copy.deepcopy(latest)
                self._apply_update(updated, update, inserted=False)
                # For the SAME Public trade, protection is monotonic. Do not
                # let a stale reconciliation $set or $unset lower/erase it.
                if str(latest.get("broker_base") or "").lower() == "public" and latest.get("client_order_id"):
                    if updated.get("client_order_id") != latest.get("client_order_id") or updated.get("broker_base") != latest.get("broker_base"):
                        raise RuntimeError("Public trade identity changed")
                    for field in ("current_stop", "pm_active_stop", "peak_price_since_entry", "pm_ratchet_level"):
                        old, new = latest.get(field), updated.get(field)
                        def valid(v):
                            return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                        if valid(old) and (not valid(new) or new < old):
                            updated[field] = old
                if doc_key(self.name, updated) != key:
                    raise RuntimeError("Trade natural key changed")
                if latest == updated:
                    return PostgresResult(matched_count=1, modified_count=0, upserted_id=None)
                clean = normalize_json(updated)
                raw = json.dumps(clean, default=_json_default)
                status = await conn.execute(
                    "update cc_collection_snapshots set payload=$3::jsonb, updated_at=now() where collection=$1 and doc_key=$2",
                    self.name, key, raw,
                )
                if status != "UPDATE 1":
                    raise RuntimeError("Trade row update was not acknowledged")
                if _record_update_event(self.name, latest, updated):
                    await conn.execute(
                        "insert into cc_events(collection, natural_key, event_type, source, occurred_at, payload) values($1,$2,$3,$4,$5,$6::jsonb)",
                        self.name, key, "upsert", "case-capital", occurred_at(updated), raw,
                    )
            _last_error = None
            return PostgresResult(matched_count=1, modified_count=1, upserted_id=None)
        except Exception as exc:
            _last_error = str(exc)[:500]
            raise RuntimeError(_last_error) from exc

    async def _persist_updated(self, existing: dict[str, Any], update: dict[str, Any], *, inserted: bool, query=None) -> PostgresResult:
        if self.name == "tf_trades" and not inserted:
            return await self._persist_trade_locked(existing, update, query=query)
        original = copy.deepcopy(existing)
        self._apply_update(existing, update, inserted=inserted)
        if existing == original:
            return PostgresResult(matched_count=0 if inserted else 1, modified_count=0, upserted_id=doc_key(self.name, existing) if inserted else None)
        key = doc_key(self.name, existing)
        if not await upsert_snapshot(self.name, key, existing, record_event=_record_update_event(self.name, original, existing)):
            raise RuntimeError(_last_error or "Postgres update failed")
        return PostgresResult(matched_count=0 if inserted else 1, modified_count=1 if existing != original else 0, upserted_id=key if inserted else None)

    async def update_one(self, query: dict[str, Any], update: dict[str, Any], upsert: bool = False, **kwargs: Any) -> PostgresResult:
        existing = await self.find_one(query)
        inserted = False
        if existing is None:
            if not upsert:
                return PostgresResult(matched_count=0, modified_count=0, upserted_id=None)
            existing = {k: v for k, v in query.items() if not k.startswith("$") and not isinstance(v, dict)}
            inserted = True
        return await self._persist_updated(existing, update, inserted=inserted, query=query)

    async def update_many(self, query: dict[str, Any], update: dict[str, Any], upsert: bool = False, **kwargs: Any) -> PostgresResult:
        rows, _ = await self._read(query)
        if not rows and upsert:
            return await self.update_one(query, update, upsert=True)
        modified = 0
        for row in rows:
            result = await self._persist_updated(row, update, inserted=False, query=query)
            modified += result.modified_count
        return PostgresResult(matched_count=len(rows), modified_count=modified)

    async def find_one_and_update(self, query: dict[str, Any], update: dict[str, Any], *, upsert: bool = False, return_document: Any = None, projection: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any] | None:
        before = await self.find_one(query, projection)
        await self.update_one(query, update, upsert=upsert)
        if return_document or before is None:
            return await self.find_one(query, projection)
        return before

    async def find_one_and_delete(self, query: dict[str, Any], projection: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any] | None:
        row = await self.find_one(query, projection)
        if row is not None:
            await self.delete_one(query)
        return row

    async def delete_one(self, query: dict[str, Any], **kwargs: Any) -> PostgresResult:
        rows, _ = await self._read(query)
        if not rows: return PostgresResult(deleted_count=0)
        return await self._delete_doc(rows[0])

    async def delete_many(self, query: dict[str, Any], **kwargs: Any) -> PostgresResult:
        rows, _ = await self._read(query)
        deleted = 0
        for row in rows: deleted += (await self._delete_doc(row)).deleted_count
        return PostgresResult(deleted_count=deleted)

    async def _delete_doc(self, doc: dict[str, Any]) -> PostgresResult:
        if _pool is None or not await init_schema(): raise RuntimeError(_last_error or "Postgres unavailable")
        async with _pool.acquire() as conn:
            result = await conn.execute("delete from cc_collection_snapshots where collection=$1 and doc_key=$2", self.name, doc_key(self.name, doc))
        return PostgresResult(deleted_count=1 if result.endswith("1") else 0)

    async def count_documents(self, query: dict[str, Any] | None = None, **kwargs: Any) -> int:
        if not await init_schema() or _pool is None:
            raise RuntimeError(_last_error or "Postgres is unavailable")
        params = [self.name]
        predicate, exact = _sql_filter(query or {}, params)
        if exact:
            async with _pool.acquire() as conn:
                return int(await conn.fetchval(f"select count(*) from cc_collection_snapshots where collection=$1 and ({predicate})", *params))
        count = 0
        async for _ in self._iter_read(query):
            count += 1
        return count

    async def distinct(self, key: str, query: dict[str, Any] | None = None, **kwargs: Any) -> list[Any]:
        values = {_path_get(row, key) async for row in self._iter_read(query)}
        return list(values)

    async def create_index(self, *args: Any, **kwargs: Any) -> str:
        return "postgres_jsonb_compat"

    def aggregate(self, pipeline: list[dict[str, Any]], **kwargs: Any) -> PostgresAggregateCursor:
        return PostgresAggregateCursor(self, pipeline)


class PostgresDatabase:
    def __getitem__(self, name: str) -> PostgresCollection:
        return PostgresCollection(name)

    def __getattr__(self, name: str) -> PostgresCollection:
        return PostgresCollection(name)


_database = PostgresDatabase()


def get_database() -> PostgresDatabase:
    return _database


CRITICAL_COLLECTIONS: tuple[str, ...] = (
    "activity_log",
    "scan_results",
    "bot_state",
    "execution_gate_checks",
    "data_truth_snapshots",
    "qc_events",
    "schedule_control_runs",
    "pm_decisions",
    "tf_queued_orders",
    "tf_trades",
    "tf_journal",
    "tf_phase_outcomes",
    "options_desk_candidates",
    "options_desk_candidate_history",
    "options_desk_orders",
    "options_desk_trades",
    "options_desk_risk_checks",
    "options_mark_audits",
    "earnings_pm_decisions",
    "case_court_sessions",
    "case_court_trials",
    "pharma_pdufa",
    "pharma_pm_decisions",
    "pharma_option_snapshots",
    "pharma_catalyst_shocks",
    "pharma_active_plays",
    "pharma_track_record",
    "kronos_forecasts",
    "kronos_prediction_audits",
    "telegram_reports",
)


def enabled() -> bool:
    return os.environ.get("POSTGRES_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}


def dsn() -> str:
    return os.environ.get("POSTGRES_DSN", "").strip()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    # ObjectId and other provider objects stringify cleanly enough for audit.
    return str(value)


def _sanitize_json(value: Any) -> Any:
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(k): _sanitize_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_sanitize_json(v) for v in value]
    return value


def normalize_json(value: Any) -> Any:
    serialized = json.dumps(value, default=_json_default, ensure_ascii=False)
    return _sanitize_json(json.loads(serialized))


def _record_update_event(collection: str, original: dict[str, Any], updated: dict[str, Any]) -> bool:
    """Keep immutable history for business changes, not timer heartbeats."""
    if collection in SNAPSHOT_ONLY_UPDATE_COLLECTIONS:
        return False
    if collection != "tf_trades":
        return True
    before = copy.deepcopy(original)
    after = copy.deepcopy(updated)
    for field in TF_TRADE_EVENT_NOISE_FIELDS:
        before.pop(field, None)
        after.pop(field, None)
    return before != after


def doc_key(collection: str, doc: dict[str, Any]) -> str:
    """Stable best-effort natural key for collection-style documents."""
    collection_keys = {
        "kronos_forecast_snapshots": ("snapshot_key",),
        "kronos_candle_predictions": ("prediction_id",),
        "kronos_candle_outcomes": ("prediction_id",),
        "kronos_pm_disagreements": ("audit_id",),
        "strategy_evidence_outcomes": ("episode_id",),
        "strategy_evidence_attempts": ("version", "episode_id"),
        "research_experiments": ("experiment_id",),
        "research_experiment_results": ("result_id",),
        "learning_shadow_proposals": ("proposal_id",),
        "iv_history": ("ticker", "provider", "feed", "method", "observation_date"),
        "pm_company_observations": ("observation_id",),
        "pm_decision_ledger": ("decision_id",),
        "pm_decision_outcomes": ("outcome_id",),
        "pm_portfolio_snapshots": ("snapshot_id",),
        "pm_policy_reports": ("report_id",),
        "pm_rebalance_intents": ("intent_id",),
        "strategy_observations": ("observation_id",),
        "strategy_shadow_contracts": ("contract_id",),
        "strategy_shadow_contract_history": ("contract_id", "history_recorded_at"),
        "execution_funnel_events": ("event_id",),
        "execution_funnel_cycles": ("cycle_id",),
        "options_performance": ("observation_id",),
        "signal_performance": ("ticker", "date", "screener_id"),
        "pm_ratchet_events": ("client_order_id", "event_at", "ratchet_level"),
    }
    natural = collection_keys.get(collection)
    if natural and all(doc.get(key) not in (None, "") for key in natural):
        return ":".join(str(doc[key]) for key in natural)
    for key in (
        "_id",
        "id",
        "order_id",
        "client_order_id",
        "session_id",
        "trial_id",
        "symbol",
        "ticker",
    ):
        if doc.get(key) not in (None, ""):
            if key == "ticker" and doc.get("pdufa_date"):
                return f"{doc[key]}:{doc['pdufa_date']}"
            return str(doc[key])
    for key in ("finished_at", "generated_at", "snapshot_at", "created_at", "ts"):
        if doc.get(key):
            return str(doc[key])
    payload = normalize_json(doc)
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{collection}:{raw}".encode("utf-8")).hexdigest()


def occurred_at(doc: dict[str, Any]) -> datetime:
    for key in ("created_at", "finished_at", "generated_at", "snapshot_at", "ts", "routed_at"):
        value = doc.get(key)
        if not value:
            continue
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                continue
    return _now()


async def init_pool() -> bool:
    global _pool, _last_error, _schema_ready
    if not enabled():
        return False
    if _pool is not None:
        # asyncpg pools are bound to the event loop that created them. Test
        # runners and short-lived maintenance jobs may create a new loop;
        # never hand an old-loop pool to it.
        try:
            current_loop = asyncio.get_running_loop()
            pool_loop = getattr(_pool, "_loop", None)
            if pool_loop is current_loop and not current_loop.is_closed():
                return True
            if pool_loop is not None and not pool_loop.is_closed() and pool_loop is not current_loop:
                _last_error = "Postgres pool belongs to another event loop"
                return False
            _pool = None
            _schema_ready = False
        except RuntimeError:
            return False
    if asyncpg is None:
        _last_error = "asyncpg is not installed"
        return False
    if not dsn():
        _last_error = "POSTGRES_DSN is empty"
        return False
    try:
        # The terminal runs on a memory-constrained VPS and stores wide JSONB
        # scan artifacts. A small bounded pool prevents concurrent dashboard
        # reads from retaining several copies of those payloads in separate
        # PostgreSQL backends. Individual requests already use explicit
        # timeouts at their service boundary.
        _pool = await asyncpg.create_pool(dsn(), min_size=1, max_size=max(1, min(2, int(os.environ.get("POSTGRES_POOL_MAX", "2")))))
        _last_error = None
        return True
    except Exception as exc:
        _last_error = str(exc)[:500]
        _pool = None
        return False


def schema_ready() -> bool:
    """Check startup state without initializing the pool or running DDL."""
    return _schema_ready and _pool is not None


async def init_schema() -> bool:
    global _schema_ready, _last_error
    if _schema_ready:
        return True
    if not await init_pool():
        return False
    assert _pool is not None
    sql = """
    create table if not exists cc_events (
      id bigserial primary key,
      collection text not null,
      natural_key text,
      event_type text not null default 'upsert',
      source text not null default 'case-capital',
      occurred_at timestamptz not null default now(),
      payload jsonb not null,
      created_at timestamptz not null default now()
    );
    create index if not exists idx_cc_events_collection_occurred
      on cc_events(collection, occurred_at desc);
    create index if not exists idx_cc_events_natural_key
      on cc_events(collection, natural_key);

    create table if not exists cc_collection_snapshots (
      collection text not null,
      doc_key text not null,
      payload jsonb not null,
      updated_at timestamptz not null default now(),
      primary key(collection, doc_key)
    );
    create index if not exists idx_cc_snapshots_updated
      on cc_collection_snapshots(collection, updated_at desc);

    create table if not exists cc_migration_runs (
      id bigserial primary key,
      started_at timestamptz not null default now(),
      completed_at timestamptz,
      status text not null,
      collections jsonb not null default '{}'::jsonb,
      error text
    );
    """
    try:
        async with _pool.acquire() as conn:
            await conn.execute(sql)
        _schema_ready = True
        _last_error = None
        return True
    except Exception as exc:
        _last_error = str(exc)[:500]
        return False


async def close_pool() -> None:
    global _pool, _schema_ready
    if _pool is not None:
        await _pool.close()
    _pool = None
    _schema_ready = False


async def get_pool() -> Any | None:
    """Return the initialized pool for bounded maintenance operations.

    This is intentionally async so callers cannot bypass schema readiness or
    accidentally use a pool from another event loop.
    """
    if not await init_schema():
        return None
    return _pool


async def write_event(
    collection: str,
    payload: dict[str, Any],
    *,
    natural_key: str | None = None,
    event_type: str = "upsert",
    source: str = "case-capital",
    at: datetime | None = None,
) -> bool:
    global _last_error
    if not await init_schema():
        return False
    assert _pool is not None
    clean = normalize_json(payload)
    try:
        async with _pool.acquire() as conn:
            await conn.execute(
                """
                insert into cc_events(collection, natural_key, event_type, source, occurred_at, payload)
                values($1, $2, $3, $4, $5, $6::jsonb)
                """,
                collection,
                natural_key,
                event_type,
                source,
                at or occurred_at(payload),
                json.dumps(clean, default=_json_default),
            )
        _last_error = None
        return True
    except Exception as exc:
        _last_error = str(exc)[:500]
        return False


async def upsert_snapshot(
    collection: str,
    key: str,
    payload: dict[str, Any],
    *,
    source: str = "case-capital",
    event_type: str = "upsert",
    record_event: bool = True,
) -> bool:
    global _last_error
    if not await init_schema():
        return False
    assert _pool is not None
    clean = normalize_json(payload)
    raw = json.dumps(clean, default=_json_default)
    try:
        async with _pool.acquire() as conn:
            await conn.execute(
                """
                insert into cc_collection_snapshots(collection, doc_key, payload, updated_at)
                values($1, $2, $3::jsonb, now())
                on conflict(collection, doc_key) do update
                set payload = excluded.payload, updated_at = excluded.updated_at
                """,
                collection,
                key,
                raw,
            )
        if record_event:
            await write_event(collection, clean, natural_key=key, event_type=event_type, source=source)
        _last_error = None
        return True
    except Exception as exc:
        _last_error = str(exc)[:500]
        return False


async def mirror_document(collection: str, doc: dict[str, Any], *, source: str = "postgres-write") -> bool:
    return await upsert_snapshot(collection, doc_key(collection, doc), doc, source=source)


async def upsert_snapshots_bulk(collection: str, docs: list[dict[str, Any]], *, source: str = "postgres-migration") -> int:
    """Write a bounded migration batch without retaining the whole collection."""
    if not docs or not await init_schema() or _pool is None:
        return 0
    rows = [(collection, doc_key(collection, normalize_json(doc)), json.dumps(normalize_json(doc), default=_json_default)) for doc in docs]
    async with _pool.acquire() as conn:
        await conn.executemany(
            """
            insert into cc_collection_snapshots(collection, doc_key, payload, updated_at)
            values($1, $2, $3::jsonb, now())
            on conflict(collection, doc_key) do update
            set payload = excluded.payload, updated_at = excluded.updated_at
            """,
            rows,
        )
    return len(rows)


async def status() -> dict[str, Any]:
    ready = await init_schema() if enabled() else False
    counts: dict[str, int] = {}
    if ready and _pool is not None:
        try:
            async with _pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    select collection, count(*)::int as count
                    from cc_collection_snapshots
                    group by collection
                    order by collection
                    """
                )
            counts = {r["collection"]: r["count"] for r in rows}
        except Exception as exc:
            global _last_error
            _last_error = str(exc)[:500]
            ready = False
    return {
        "enabled": enabled(),
        "ready": ready,
        "dsn_configured": bool(dsn()),
        "schema_ready": _schema_ready,
        "last_error": _last_error,
        "mirrored_counts": counts,
        "critical_collections": list(CRITICAL_COLLECTIONS),
        "read_stats": dict(_read_stats),
        "read_batch_size": READ_BATCH_SIZE,
    }
