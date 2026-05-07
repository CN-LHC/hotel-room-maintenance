from __future__ import annotations

import json
import mimetypes
import os
import sqlite3
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse


APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "frontend" / "dist"
DATA_DIR = APP_DIR / "data"
DB_PATH = Path(os.environ.get("HOTEL_ROOM_DB", DATA_DIR / "hotel_rooms.db"))
SEED_PATH = DATA_DIR / "seed.json"


STATUS_OPTIONS = [
    {"value": "clean", "label": "干净房", "occupied": False},
    {"value": "today_checkin", "label": "当天入住", "occupied": True},
    {"value": "stayover", "label": "已续住", "occupied": True},
    {"value": "due_out", "label": "待退房", "occupied": True},
    {"value": "out_of_service", "label": "停用/维修", "occupied": False},
    {"value": "dirty", "label": "脏房", "occupied": False},
]


WINDOW_OPTIONS = ["无窗", "内窗", "外窗", "未知"]


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS room_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    bed_label TEXT NOT NULL DEFAULT '',
    default_window_type TEXT NOT NULL DEFAULT '未知',
    list_price REAL,
    channel_price REAL,
    expected_price REAL,
    hourly_price TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_no TEXT NOT NULL UNIQUE,
    room_type_id INTEGER NOT NULL REFERENCES room_types(id),
    bed_size TEXT NOT NULL DEFAULT '',
    window_type TEXT NOT NULL DEFAULT '未知',
    floor TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    notes TEXT NOT NULL DEFAULT '',
    source_marker TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS daily_room_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_date TEXT NOT NULL,
    room_id INTEGER NOT NULL REFERENCES rooms(id),
    status TEXT NOT NULL DEFAULT 'clean',
    occupied INTEGER NOT NULL DEFAULT 0,
    channel_id INTEGER REFERENCES channels(id),
    guest_name TEXT NOT NULL DEFAULT '',
    invoice_price REAL,
    actual_price REAL,
    maintenance_note TEXT NOT NULL DEFAULT '',
    day_count TEXT NOT NULL DEFAULT '',
    source_room_type TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (business_date, room_id)
);
"""


def get_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return None if row is None else {key: row[key] for key in row.keys()}


def truthy(value: Any) -> int:
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (int, float)):
        return 1 if value else 0
    if isinstance(value, str):
        return 1 if value.lower() in {"1", "true", "yes", "on", "入住", "occupied"} else 0
    return 0


def numeric_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def ensure_database() -> None:
    with get_db() as conn:
        conn.executescript(SCHEMA_SQL)
        room_count = conn.execute("SELECT COUNT(*) AS count FROM rooms").fetchone()["count"]
        if room_count == 0:
            seed_database(conn)


def seed_database(conn: sqlite3.Connection) -> None:
    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))

    type_ids: dict[str, int] = {}
    for item in seed["room_types"]:
        cur = conn.execute(
            """
            INSERT INTO room_types
                (name, bed_label, default_window_type, list_price, channel_price, expected_price, hourly_price)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["name"],
                item.get("bed_label", ""),
                item.get("default_window_type", "未知"),
                numeric_or_none(item.get("list_price")),
                numeric_or_none(item.get("channel_price")),
                numeric_or_none(item.get("expected_price")),
                item.get("hourly_price", ""),
            ),
        )
        type_ids[item["name"]] = cur.lastrowid

    channel_ids: dict[str, int] = {}
    for channel in seed["channels"]:
        cur = conn.execute("INSERT INTO channels (name) VALUES (?)", (channel,))
        channel_ids[channel] = cur.lastrowid

    room_ids: dict[str, int] = {}
    for index, room in enumerate(seed["rooms"], start=1):
        room_type_id = type_ids[room["room_type"]]
        cur = conn.execute(
            """
            INSERT INTO rooms
                (room_no, room_type_id, bed_size, window_type, floor, sort_order, notes, source_marker)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                room["room_no"],
                room_type_id,
                room.get("bed_size", ""),
                room.get("window_type", "未知"),
                room.get("floor", ""),
                index,
                room.get("notes", ""),
                room.get("source_marker", ""),
            ),
        )
        room_ids[room["room_no"]] = cur.lastrowid

    for record in seed["daily_records"]:
        channel_id = channel_ids.get(record.get("channel", ""))
        conn.execute(
            """
            INSERT INTO daily_room_records
                (business_date, room_id, status, occupied, channel_id, guest_name, invoice_price,
                 actual_price, maintenance_note, day_count, source_room_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["business_date"],
                room_ids[record["room_no"]],
                record.get("status", "clean"),
                truthy(record.get("occupied")),
                channel_id,
                record.get("guest_name", ""),
                numeric_or_none(record.get("invoice_price")),
                numeric_or_none(record.get("actual_price")),
                record.get("maintenance_note", ""),
                record.get("day_count", ""),
                record.get("source_room_type", ""),
            ),
        )


def fetch_all(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [row_to_dict(row) for row in conn.execute(sql, params).fetchall()]


def fetch_one(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    return row_to_dict(conn.execute(sql, params).fetchone())


def get_dashboard(conn: sqlite3.Connection, business_date: str) -> dict[str, Any]:
    rooms = fetch_all(
        conn,
        """
        SELECT
            r.id,
            r.room_no,
            r.bed_size,
            r.window_type,
            r.floor,
            r.notes,
            r.active,
            rt.id AS room_type_id,
            rt.name AS room_type,
            rt.list_price,
            rt.channel_price,
            rt.expected_price,
            rt.hourly_price,
            dr.id AS record_id,
            dr.business_date,
            COALESCE(dr.status, 'clean') AS status,
            COALESCE(dr.occupied, 0) AS occupied,
            dr.channel_id,
            c.name AS channel,
            COALESCE(dr.guest_name, '') AS guest_name,
            dr.invoice_price,
            dr.actual_price,
            COALESCE(dr.maintenance_note, '') AS maintenance_note,
            COALESCE(dr.day_count, '') AS day_count,
            COALESCE(dr.source_room_type, '') AS source_room_type
        FROM rooms r
        JOIN room_types rt ON rt.id = r.room_type_id
        LEFT JOIN daily_room_records dr
            ON dr.room_id = r.id AND dr.business_date = ?
        LEFT JOIN channels c ON c.id = dr.channel_id
        WHERE r.active = 1
        ORDER BY r.sort_order, r.room_no
        """,
        (business_date,),
    )

    total = len(rooms)
    occupied = sum(1 for room in rooms if room["occupied"])
    clean = sum(1 for room in rooms if room["status"] == "clean")
    dirty = sum(1 for room in rooms if room["status"] == "dirty")
    out_of_service = sum(1 for room in rooms if room["status"] == "out_of_service")
    due_out = sum(1 for room in rooms if room["status"] == "due_out")
    by_channel: dict[str, int] = {}
    for room in rooms:
        channel = room.get("channel") or "未登记"
        if room["occupied"]:
            by_channel[channel] = by_channel.get(channel, 0) + 1

    return {
        "business_date": business_date,
        "summary": {
            "total": total,
            "occupied": occupied,
            "available": max(total - occupied - out_of_service, 0),
            "clean": clean,
            "dirty": dirty,
            "due_out": due_out,
            "out_of_service": out_of_service,
            "occupancy_rate": round((occupied / total) * 100, 1) if total else 0,
            "by_channel": by_channel,
        },
        "rooms": rooms,
    }


def parse_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length", "0"))
    if length == 0:
        return {}
    raw = handler.rfile.read(length).decode("utf-8")
    if not raw.strip():
        return {}
    return json.loads(raw)


def response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def error(handler: BaseHTTPRequestHandler, status: int, message: str) -> None:
    response(handler, status, {"error": message})


def safe_static_path(path: str) -> Path | None:
    if path in {"", "/"}:
        path = "/index.html"
    candidate = (STATIC_DIR / unquote(path.lstrip("/"))).resolve()
    try:
        candidate.relative_to(STATIC_DIR.resolve())
    except ValueError:
        return None
    if candidate.exists() and candidate.is_file():
        return candidate

    # Let Vue Router handle direct visits such as /dashboard, /rooms and /types.
    if Path(path).suffix == "":
        index_file = STATIC_DIR / "index.html"
        return index_file if index_file.exists() else None

    return None


class HotelRoomHandler(BaseHTTPRequestHandler):
    server_version = "HotelRoomMaintenance/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self.handle_api_get(parsed.path, parse_qs(parsed.query))
            return

        static_file = safe_static_path(parsed.path)
        if static_file is None:
            self.send_error(404, "File not found")
            return

        content_type = mimetypes.guess_type(static_file.name)[0] or "application/octet-stream"
        data = static_file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        self.handle_mutation("POST")

    def do_PUT(self) -> None:
        self.handle_mutation("PUT")

    def do_DELETE(self) -> None:
        self.handle_mutation("DELETE")

    def handle_api_get(self, path: str, query: dict[str, list[str]]) -> None:
        with get_db() as conn:
            if path == "/api/health":
                response(self, 200, {"ok": True, "database": str(DB_PATH)})
            elif path == "/api/meta":
                response(
                    self,
                    200,
                    {
                        "today": date.today().isoformat(),
                        "statuses": STATUS_OPTIONS,
                        "window_types": WINDOW_OPTIONS,
                        "channels": fetch_all(conn, "SELECT id, name FROM channels WHERE active = 1 ORDER BY name"),
                        "room_types": fetch_all(
                            conn,
                            """
                            SELECT id, name, bed_label, default_window_type, list_price, channel_price,
                                   expected_price, hourly_price, active
                            FROM room_types
                            WHERE active = 1
                            ORDER BY id
                            """,
                        ),
                    },
                )
            elif path == "/api/dashboard":
                business_date = query.get("date", [date.today().isoformat()])[0]
                response(self, 200, get_dashboard(conn, business_date))
            elif path == "/api/rooms":
                response(self, 200, {"rooms": get_rooms(conn)})
            elif path == "/api/room-types":
                response(self, 200, {"room_types": get_room_types(conn)})
            elif path == "/api/channels":
                response(self, 200, {"channels": get_channels(conn)})
            else:
                error(self, 404, "接口不存在")

    def handle_mutation(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            payload = {} if method == "DELETE" else parse_body(self)
            with get_db() as conn:
                if path == "/api/daily-records" and method in {"POST", "PUT"}:
                    saved = save_daily_record(conn, payload)
                    response(self, 200, {"record": saved})
                elif path == "/api/rooms" and method == "POST":
                    saved = create_room(conn, payload)
                    response(self, 201, {"room": saved})
                elif path == "/api/rooms/reorder" and method == "PUT":
                    reorder_rooms(conn, payload)
                    response(self, 200, {"rooms": get_rooms(conn)})
                elif path.startswith("/api/rooms/") and method == "PUT":
                    room_id = int(path.rsplit("/", 1)[1])
                    saved = update_room(conn, room_id, payload)
                    response(self, 200, {"room": saved})
                elif path.startswith("/api/rooms/") and method == "DELETE":
                    room_id = int(path.rsplit("/", 1)[1])
                    delete_room(conn, room_id)
                    response(self, 200, {"ok": True})
                elif path == "/api/room-types" and method == "POST":
                    saved = create_room_type(conn, payload)
                    response(self, 201, {"room_type": saved})
                elif path.startswith("/api/room-types/") and method == "PUT":
                    type_id = int(path.rsplit("/", 1)[1])
                    saved = update_room_type(conn, type_id, payload)
                    response(self, 200, {"room_type": saved})
                elif path.startswith("/api/room-types/") and method == "DELETE":
                    type_id = int(path.rsplit("/", 1)[1])
                    delete_room_type(conn, type_id)
                    response(self, 200, {"ok": True})
                elif path == "/api/channels" and method == "POST":
                    saved = create_channel(conn, payload)
                    response(self, 201, {"channel": saved})
                elif path.startswith("/api/channels/") and method == "PUT":
                    channel_id = int(path.rsplit("/", 1)[1])
                    saved = update_channel(conn, channel_id, payload)
                    response(self, 200, {"channel": saved})
                elif path.startswith("/api/channels/") and method == "DELETE":
                    channel_id = int(path.rsplit("/", 1)[1])
                    delete_channel(conn, channel_id)
                    response(self, 200, {"ok": True})
                else:
                    error(self, 404, "接口不存在")
        except sqlite3.IntegrityError as exc:
            error(self, 409, f"数据冲突：{exc}")
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            error(self, 400, f"请求参数错误：{exc}")


def get_rooms(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return fetch_all(
        conn,
        """
        SELECT r.id, r.room_no, r.room_type_id, rt.name AS room_type, r.bed_size, r.window_type,
               r.floor, r.sort_order, r.active, r.notes, r.source_marker
        FROM rooms r
        JOIN room_types rt ON rt.id = r.room_type_id
        ORDER BY r.active DESC, r.sort_order, r.room_no
        """,
    )


def reorder_rooms(conn: sqlite3.Connection, payload: dict[str, Any]) -> None:
    room_ids = payload.get("room_ids")
    if not isinstance(room_ids, list) or not room_ids:
        raise ValueError("缺少房间排序")

    ordered_ids = [int(room_id) for room_id in room_ids]
    if len(ordered_ids) != len(set(ordered_ids)):
        raise ValueError("房间排序不能重复")

    room_ids_in_db = {row["id"] for row in conn.execute("SELECT id FROM rooms").fetchall()}
    if set(ordered_ids) != room_ids_in_db:
        raise ValueError("房间排序与当前房间列表不一致")

    for sort_order, room_id in enumerate(ordered_ids, start=1):
        conn.execute(
            "UPDATE rooms SET sort_order = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (sort_order, room_id),
        )


def get_room_types(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return fetch_all(
        conn,
        """
        SELECT id, name, bed_label, default_window_type, list_price, channel_price,
               expected_price, hourly_price, active
        FROM room_types
        ORDER BY active DESC, id
        """,
    )


def get_channels(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return fetch_all(
        conn,
        """
        SELECT id, name, active
        FROM channels
        ORDER BY active DESC, name
        """,
    )


def create_channel(conn: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    name = text(payload["name"])
    if not name:
        raise ValueError("渠道名称不能为空")

    existing = fetch_one(conn, "SELECT id, active FROM channels WHERE name = ?", (name,))
    if existing:
        if existing["active"]:
            raise ValueError("渠道已存在")
        conn.execute("UPDATE channels SET active = 1 WHERE id = ?", (existing["id"],))
        return fetch_one(conn, "SELECT id, name, active FROM channels WHERE id = ?", (existing["id"],))

    cur = conn.execute("INSERT INTO channels (name) VALUES (?)", (name,))
    return fetch_one(conn, "SELECT id, name, active FROM channels WHERE id = ?", (cur.lastrowid,))


def update_channel(conn: sqlite3.Connection, channel_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    name = text(payload["name"])
    if not name:
        raise ValueError("渠道名称不能为空")

    active = truthy(payload.get("active", 1))
    conn.execute("UPDATE channels SET name = ?, active = ? WHERE id = ?", (name, active, channel_id))
    saved = fetch_one(conn, "SELECT id, name, active FROM channels WHERE id = ?", (channel_id,))
    if saved is None:
        raise ValueError("渠道不存在")
    return saved


def delete_room(conn: sqlite3.Connection, room_id: int) -> None:
    used_count = conn.execute(
        "SELECT COUNT(*) AS count FROM daily_room_records WHERE room_id = ?",
        (room_id,),
    ).fetchone()["count"]
    if used_count:
        raise ValueError("该房间已有历史房态记录，请使用停用保留历史")

    cur = conn.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
    if cur.rowcount == 0:
        raise ValueError("房间不存在")


def delete_channel(conn: sqlite3.Connection, channel_id: int) -> None:
    used_count = conn.execute(
        "SELECT COUNT(*) AS count FROM daily_room_records WHERE channel_id = ?",
        (channel_id,),
    ).fetchone()["count"]
    if used_count:
        raise ValueError("该渠道已有历史房态记录，请使用停用保留历史")

    cur = conn.execute("DELETE FROM channels WHERE id = ?", (channel_id,))
    if cur.rowcount == 0:
        raise ValueError("渠道不存在")


def save_daily_record(conn: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    business_date = text(payload["business_date"])
    room_id = int(payload["room_id"])
    status = text(payload.get("status", "clean")) or "clean"
    occupied = truthy(payload.get("occupied"))
    channel_id = int(payload["channel_id"]) if payload.get("channel_id") else None

    conn.execute(
        """
        INSERT INTO daily_room_records
            (business_date, room_id, status, occupied, channel_id, guest_name, invoice_price,
             actual_price, maintenance_note, day_count, source_room_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(business_date, room_id) DO UPDATE SET
            status = excluded.status,
            occupied = excluded.occupied,
            channel_id = excluded.channel_id,
            guest_name = excluded.guest_name,
            invoice_price = excluded.invoice_price,
            actual_price = excluded.actual_price,
            maintenance_note = excluded.maintenance_note,
            day_count = excluded.day_count,
            source_room_type = excluded.source_room_type,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            business_date,
            room_id,
            status,
            occupied,
            channel_id,
            text(payload.get("guest_name")),
            numeric_or_none(payload.get("invoice_price")),
            numeric_or_none(payload.get("actual_price")),
            text(payload.get("maintenance_note")),
            text(payload.get("day_count")),
            text(payload.get("source_room_type")),
        ),
    )
    return fetch_one(
        conn,
        """
        SELECT dr.*, c.name AS channel
        FROM daily_room_records dr
        LEFT JOIN channels c ON c.id = dr.channel_id
        WHERE dr.business_date = ? AND dr.room_id = ?
        """,
        (business_date, room_id),
    )


def create_room(conn: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    max_order = conn.execute("SELECT COALESCE(MAX(sort_order), 0) AS value FROM rooms").fetchone()["value"]
    room_type_id = int(payload["room_type_id"])
    room_type = fetch_one(
        conn,
        "SELECT bed_label, default_window_type FROM room_types WHERE id = ? AND active = 1",
        (room_type_id,),
    )
    if room_type is None:
        raise ValueError("房型不存在或已停用")
    cur = conn.execute(
        """
        INSERT INTO rooms (room_no, room_type_id, bed_size, window_type, floor, sort_order, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            text(payload["room_no"]),
            room_type_id,
            room_type["bed_label"],
            room_type["default_window_type"] or "未知",
            text(payload.get("floor")),
            max_order + 1,
            text(payload.get("notes")),
        ),
    )
    return fetch_one(conn, "SELECT * FROM rooms WHERE id = ?", (cur.lastrowid,))


def update_room(conn: sqlite3.Connection, room_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    room_type_id = int(payload["room_type_id"])
    room_type = fetch_one(
        conn,
        "SELECT bed_label, default_window_type FROM room_types WHERE id = ?",
        (room_type_id,),
    )
    if room_type is None:
        raise ValueError("房型不存在")
    active = truthy(payload.get("active", 1))
    conn.execute(
        """
        UPDATE rooms
        SET room_no = ?, room_type_id = ?, bed_size = ?, window_type = ?, floor = ?,
            notes = ?, active = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            text(payload["room_no"]),
            room_type_id,
            room_type["bed_label"],
            room_type["default_window_type"] or "未知",
            text(payload.get("floor")),
            text(payload.get("notes")),
            active,
            room_id,
        ),
    )
    saved = fetch_one(conn, "SELECT * FROM rooms WHERE id = ?", (room_id,))
    if saved is None:
        raise ValueError("房间不存在")
    return saved


def create_room_type(conn: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    name = text(payload["name"])
    if not name:
        raise ValueError("房型名称不能为空")

    existing = fetch_one(conn, "SELECT id, active FROM room_types WHERE name = ?", (name,))
    if existing:
        if existing["active"]:
            raise ValueError("房型已存在")
        payload = {**payload, "active": 1}
        return update_room_type(conn, existing["id"], payload)

    cur = conn.execute(
        """
        INSERT INTO room_types
            (name, bed_label, default_window_type, list_price, channel_price, expected_price, hourly_price)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            text(payload.get("bed_label")),
            text(payload.get("default_window_type")) or "未知",
            numeric_or_none(payload.get("list_price")),
            numeric_or_none(payload.get("channel_price")),
            numeric_or_none(payload.get("expected_price")),
            text(payload.get("hourly_price")),
        ),
    )
    return fetch_one(conn, "SELECT * FROM room_types WHERE id = ?", (cur.lastrowid,))


def update_room_type(conn: sqlite3.Connection, type_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    active = truthy(payload.get("active", 1))
    conn.execute(
        """
        UPDATE room_types
        SET name = ?, bed_label = ?, default_window_type = ?, list_price = ?, channel_price = ?,
            expected_price = ?, hourly_price = ?, active = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            text(payload["name"]),
            text(payload.get("bed_label")),
            text(payload.get("default_window_type")) or "未知",
            numeric_or_none(payload.get("list_price")),
            numeric_or_none(payload.get("channel_price")),
            numeric_or_none(payload.get("expected_price")),
            text(payload.get("hourly_price")),
            active,
            type_id,
        ),
    )
    saved = fetch_one(conn, "SELECT * FROM room_types WHERE id = ?", (type_id,))
    if saved is None:
        raise ValueError("房型不存在")
    return saved


def delete_room_type(conn: sqlite3.Connection, type_id: int) -> None:
    used_count = conn.execute(
        "SELECT COUNT(*) AS count FROM rooms WHERE room_type_id = ?",
        (type_id,),
    ).fetchone()["count"]
    if used_count:
        raise ValueError("该房型已有房间使用，请使用停用保留历史")

    cur = conn.execute("DELETE FROM room_types WHERE id = ?", (type_id,))
    if cur.rowcount == 0:
        raise ValueError("房型不存在")


def run() -> None:
    ensure_database()
    host = os.environ.get("HOTEL_ROOM_HOST", "127.0.0.1")
    port = int(os.environ.get("HOTEL_ROOM_PORT", "8000"))
    httpd = ThreadingHTTPServer((host, port), HotelRoomHandler)
    print(f"酒店房态维护应用已启动：http://{host}:{port}")
    print(f"数据库：{DB_PATH}")
    httpd.serve_forever()


if __name__ == "__main__":
    run()
