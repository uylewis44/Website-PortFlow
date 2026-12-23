import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8080"))
ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(ROOT, "portflow.db"))
JWT_SECRET = os.environ.get("JWT_SECRET") or secrets.token_hex(32)


def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = db()
    schema_path = os.path.join(ROOT, "schema.sql")
    if os.path.isfile(schema_path):
        with open(schema_path, "r", encoding="utf-8") as schema_file:
            connection.executescript(schema_file.read())
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS account_profiles (
            user_id INTEGER PRIMARY KEY,
            phone TEXT NOT NULL DEFAULT '',
            bank_name TEXT NOT NULL DEFAULT '',
            bank_account_name TEXT NOT NULL DEFAULT '',
            bank_account_number TEXT NOT NULL DEFAULT '',
            wallet_provider TEXT NOT NULL DEFAULT '',
            wallet_account TEXT NOT NULL DEFAULT '',
            linkedin_url TEXT NOT NULL DEFAULT '',
            behance_url TEXT NOT NULL DEFAULT '',
            dribbble_url TEXT NOT NULL DEFAULT '',
            instagram_url TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS freelancers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            initials TEXT NOT NULL,
            rating REAL DEFAULT 0,
            hourly_rate INTEGER DEFAULT 0,
            bio TEXT
        );
        CREATE TABLE IF NOT EXISTS portfolios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            freelancer_id INTEGER,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            image TEXT,
            likes INTEGER DEFAULT 0,
            visibility TEXT DEFAULT 'public',
            FOREIGN KEY(freelancer_id) REFERENCES freelancers(id)
        );
        CREATE TABLE IF NOT EXISTS project_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            freelancer_id INTEGER,
            title TEXT NOT NULL,
            description TEXT,
            budget TEXT,
            deadline TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER DEFAULT 1,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            status TEXT DEFAULT 'todo',
            assignee TEXT,
            due_date TEXT
        );
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_request_id INTEGER,
            amount INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            provider TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    user_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(users)").fetchall()
    }
    if "status" not in user_columns:
        connection.execute(
            "ALTER TABLE users ADD COLUMN status TEXT NOT NULL DEFAULT 'active'"
        )
    freelancer_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(freelancers)").fetchall()
    }
    if "user_id" not in freelancer_columns:
        connection.execute("ALTER TABLE freelancers ADD COLUMN user_id INTEGER")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS freelancers_user_id_unique ON freelancers(user_id)"
    )

    if connection.execute("SELECT COUNT(*) FROM freelancers").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO freelancers(name, role, initials, rating, hourly_rate, bio) VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("Nguyễn Minh Huyền", "Brand Designer", "MH", 4.8, 3000000, "Thiết kế nhận diện thương hiệu."),
                ("Nguyễn Thành Uy", "3D & Motion Designer", "NU", 4.9, 3500000, "Thiết kế 3D và animation."),
                ("Huỳnh Thùy Như", "UI/UX Designer", "HN", 4.7, 2800000, "Thiết kế sản phẩm số."),
                ("Trần Cẩm Tú", "Illustrator & Artist", "TC", 4.8, 2500000, "Illustration và visual design."),
            ],
        )

    if connection.execute("SELECT COUNT(*) FROM portfolios").fetchone()[0] == 0:
        portfolios = [
            (1, "Nova — Brand Identity", "Branding", "Bộ nhận diện thương hiệu Nova", "https://images.unsplash.com/photo-1634942537034-2531766767d1?auto=format&fit=crop&w=900&q=85", 248),
            (3, "SafeSpace Mobile App", "UI/UX", "Ứng dụng sức khỏe tinh thần", "https://images.unsplash.com/photo-1558655146-d09347e92766?auto=format&fit=crop&w=900&q=85", 192),
            (2, "Orbit — 3D Type Study", "3D", "Nghiên cứu typography ba chiều", "https://images.unsplash.com/photo-1618005198919-d3d4b5a92ead?auto=format&fit=crop&w=900&q=85", 318),
            (4, "Motion Title Sequence", "Video", "Motion graphics cho thương hiệu", "https://images.unsplash.com/photo-1536240478700-b869070f9279?auto=format&fit=crop&w=900&q=85", 156),
            (4, "Botanic Editorial", "Illustration", "Bộ illustration chủ đề thiên nhiên", "https://images.unsplash.com/photo-1547891654-e66ed7ebb968?auto=format&fit=crop&w=900&q=85", 223),
            (3, "FinTech Dashboard", "UI/UX", "Giao diện quản lý tài chính", "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=900&q=85", 287),
        ]
        connection.executemany(
            "INSERT INTO portfolios(freelancer_id,title,category,description,image,likes) VALUES (?, ?, ?, ?, ?, ?)",
            portfolios,
        )

    if connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0:
        connection.execute(
            "INSERT INTO projects(title,status,progress) VALUES (?, 'active', 68)",
            ("Thiết kế nhận diện thương hiệu",),
        )
    project_id = connection.execute(
        "SELECT id FROM projects ORDER BY id LIMIT 1"
    ).fetchone()[0]

    if connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO tasks(project_id,title,description,category,status,assignee,due_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (project_id, "Research & moodboard", "Research đối thủ và định hướng hình ảnh", "Branding", "todo", "HN", "28 Th12"),
                (project_id, "Lên concept màu sắc", "Chuẩn hóa tone và key visual", "Strategy", "todo", "TC", "30 Th12"),
                (project_id, "Thiết kế landing page", "Hero, giới thiệu và portfolio", "UI/UX", "doing", "MU", "31 Th12"),
                (project_id, "Thiết kế logo", "Hoàn thiện 3 hướng khác nhau", "Identity", "doing", "HN", "02 Th1"),
                (project_id, "Bản mockup bao bì", "Chờ phản hồi lần chỉnh sửa đầu tiên", "Packaging", "review", "TC", "Hôm nay"),
                (project_id, "Brief & scope", "Đã chốt yêu cầu và thời gian", "Research", "done", "HN", "24 Th12"),
            ],
        )

    if connection.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO categories(name,sort_order) VALUES (?, ?)",
            [
                ("UI/UX", 1),
                ("Branding", 2),
                ("3D", 3),
                ("Video", 4),
                ("Illustration", 5),
            ],
        )

    if connection.execute("SELECT COUNT(*) FROM system_config").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO system_config(key,value) VALUES (?, ?)",
            [
                ("platform_fee_percent", "10"),
                ("deposit_percent_default", "50"),
                ("site_name", "PortFrame"),
                ("currency", "VND"),
            ],
        )

    admin_seed_password = os.environ.get("PORTFLOW_ADMIN_SEED_PASSWORD", "")
    if admin_seed_password:
        for name, email in [
            ("Quản trị viên 1", "admin1@portframe.vn"),
            ("Quản trị viên 2", "admin2@portframe.vn"),
        ]:
            if not connection.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
                digest, salt = hash_password(admin_seed_password)
                connection.execute(
                    "INSERT INTO users(name,email,password_hash,password_salt,role) VALUES (?, ?, ?, ?, 'admin')",
                    (name, email, digest, salt),
                )

    customer_email = "customer@portframe.vn"
    customer = connection.execute(
        "SELECT id,role FROM users WHERE email=?", (customer_email,)
    ).fetchone()
    customer_seed_password = os.environ.get("PORTFLOW_DEMO_CUSTOMER_PASSWORD", "")
    if not customer and customer_seed_password:
        digest, salt = hash_password(customer_seed_password)
        cursor = connection.execute(
            "INSERT INTO users(name,email,password_hash,password_salt,role) VALUES (?, ?, ?, ?, 'customer')",
            ("Khách hàng demo", customer_email, digest, salt),
        )
        customer = {"id": cursor.lastrowid, "role": "customer"}

    if customer and customer["role"] == "customer":
        request_title = "Thiết kế nhận diện thương hiệu"
        project_request = connection.execute(
            "SELECT id FROM project_requests WHERE customer_id=? AND title=? ORDER BY id LIMIT 1",
            (customer["id"], request_title),
        ).fetchone()
        if not project_request:
            cursor = connection.execute(
                """INSERT INTO project_requests(customer_id,freelancer_id,title,description,budget,status)
                   VALUES (?, 1, ?, ?, ?, 'accepted')""",
                (customer["id"], request_title,
                 "Dự án demo để theo dõi tiến độ bàn giao nhận diện thương hiệu.",
                 "12.000.000 VNĐ"),
            )
            project_request_id = cursor.lastrowid
        else:
            project_request_id = project_request["id"]

        proposal = connection.execute(
            "SELECT id FROM proposals WHERE request_id=? ORDER BY id LIMIT 1",
            (project_request_id,),
        ).fetchone()
        if not proposal:
            cursor = connection.execute(
                """INSERT INTO proposals(request_id,freelancer_id,fee,status)
                   VALUES (?, 1, 12000000, 'accepted')""",
                (project_request_id,),
            )
            proposal_id = cursor.lastrowid
        else:
            proposal_id = proposal["id"]

        contract = connection.execute(
            "SELECT id FROM contracts WHERE proposal_id=?", (proposal_id,)
        ).fetchone()
        if not contract:
            cursor = connection.execute(
                """INSERT INTO contracts(proposal_id,request_id,signed_at,status)
                   VALUES (?, ?, CURRENT_TIMESTAMP, 'signed')""",
                (proposal_id, project_request_id),
            )
            contract_id = cursor.lastrowid
        else:
            contract_id = contract["id"]

        tracked_project = connection.execute(
            "SELECT id FROM projects WHERE contract_id=?", (contract_id,)
        ).fetchone()
        if not tracked_project:
            unlinked_project = connection.execute(
                "SELECT id FROM projects WHERE title=? AND contract_id IS NULL ORDER BY id LIMIT 1",
                (request_title,),
            ).fetchone()
            if unlinked_project:
                connection.execute(
                    "UPDATE projects SET contract_id=?,status='active',progress=68 WHERE id=?",
                    (contract_id, unlinked_project["id"]),
                )
            else:
                cursor = connection.execute(
                    "INSERT INTO projects(contract_id,title,status,progress) VALUES (?, ?, 'active', 68)",
                    (contract_id, request_title),
                )
    for freelancer_user in connection.execute(
        "SELECT id,name FROM users WHERE role='freelancer' ORDER BY id"
    ).fetchall():
        linked = connection.execute(
            "SELECT id FROM freelancers WHERE user_id=?",
            (freelancer_user["id"],),
        ).fetchone()
        if not linked:
            connection.execute(
                """INSERT INTO freelancers(user_id,name,role,initials)
                   VALUES (?, ?, 'Chưa cập nhật lĩnh vực', ?)""",
                (
                    freelancer_user["id"],
                    freelancer_user["name"],
                    name_initials(freelancer_user["name"]),
                ),
            )
    connection.commit()
    connection.close()


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000).hex()
    return digest, salt


def valid_http_url(value):
    if not value:
        return True
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def name_initials(name):
    parts = name.split()
    return "".join(part[0] for part in parts[-2:]).upper() or "F"


def create_token(user):
    payload = json.dumps({"id": user["id"], "email": user["email"], "role": user["role"]}, separators=(",", ":"))
    encoded = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    signature = hmac.new(JWT_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return f"{encoded}.{signature}"


def verify_token(token):
    if not token:
        return None
    try:
        encoded, signature = token.split(".", 1)
        expected = hmac.new(JWT_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        padding = "=" * (-len(encoded) % 4)
        payload = json.loads(base64.urlsafe_b64decode(encoded + padding).decode())
        return payload
    except Exception:
        return None


def rows_to_list(rows):
    return [dict(row) for row in rows]


class Handler(BaseHTTPRequestHandler):
    server_version = "PortFlowBackend/1.0"

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
        return json.loads(text)

    def current_user(self):
        header = self.headers.get("Authorization", "")
        token = header.removeprefix("Bearer ").strip()
        payload = verify_token(token)
        if not payload:
            return None
        connection = db()
        row = connection.execute(
            "SELECT id,email,role,name,status FROM users WHERE id=?",
            (payload.get("id"),),
        ).fetchone()
        connection.close()
        if not row or row["status"] != "active":
            return None
        return dict(row)

    def require_admin(self):
        user = self.current_user()
        if not user:
            self.send_json(401, {"error": "Vui lòng đăng nhập lại"})
            return None
        if user["role"] != "admin":
            self.send_json(403, {"error": "Chỉ tài khoản Quản trị viên được truy cập"})
            return None
        return user

    def require_customer(self):
        user = self.current_user()
        if not user:
            self.send_json(401, {"error": "Vui lòng đăng nhập lại"})
            return None
        if user["role"] != "customer":
            self.send_json(403, {"error": "Chỉ tài khoản Khách hàng được truy cập"})
            return None
        return user

    def require_freelancer(self):
        user = self.current_user()
        if not user:
            self.send_json(401, {"error": "Vui lòng đăng nhập lại"})
            return None
        if user["role"] != "freelancer":
            self.send_json(403, {"error": "Chỉ tài khoản Freelancer được quản lý công việc"})
            return None
        return user

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            return self.send_json(200, {"status": "ok", "service": "PortFlow API"})

        if path == "/api/db/status":
            connection = db()
            table_names = [
                "users", "account_profiles", "wallets", "freelancers", "categories", "portfolios",
                "post_media", "project_requests", "chat_rooms", "messages",
                "proposals", "contracts", "projects", "milestones", "tasks",
                "drafts", "feedback", "escrow", "invoices", "transactions",
                "payouts", "reviews", "disputes", "notifications", "audit_logs",
                "reports", "system_config",
            ]
            counts = {}
            for table_name in table_names:
                exists = connection.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?",
                    (table_name,),
                ).fetchone()[0]
                counts[table_name] = connection.execute(
                    f"SELECT COUNT(*) FROM {table_name}"
                ).fetchone()[0] if exists else 0
            connection.close()
            return self.send_json(200, {"database": DB_PATH, "engine": "SQLite", "tables": counts})

        if path == "/api/me":
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Phiên đăng nhập không hợp lệ"})
            connection = db()
            row = connection.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
            connection.close()
            if not row:
                return self.send_json(401, {"error": "Phiên đăng nhập không hợp lệ"})
            return self.send_json(200, {"item": {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}})

        if path == "/api/profile":
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Vui lòng đăng nhập lại"})
            connection = db()
            if user["role"] == "admin":
                row = connection.execute(
                    "SELECT id,name,email,role FROM users WHERE id=?",
                    (user["id"],),
                ).fetchone()
            else:
                row = connection.execute(
                    """SELECT u.id,u.name,u.email,u.role,
                              p.phone,p.bank_name,p.bank_account_name,p.bank_account_number,
                              p.wallet_provider,p.wallet_account,p.linkedin_url,p.behance_url,
                              p.dribbble_url,p.instagram_url,
                              COALESCE(f.role,'') AS profession
                       FROM users u LEFT JOIN account_profiles p ON p.user_id=u.id
                       LEFT JOIN freelancers f ON f.user_id=u.id
                       WHERE u.id=?""",
                    (user["id"],),
                ).fetchone()
            connection.close()
            if not row:
                return self.send_json(404, {"error": "Không tìm thấy hồ sơ tài khoản"})
            item = dict(row)
            if user["role"] == "customer":
                for field in ("linkedin_url", "behance_url", "dribbble_url", "instagram_url", "profession"):
                    item.pop(field, None)
            return self.send_json(200, {"item": item})

        if path.startswith("/api/admin/"):
            if not self.require_admin():
                return
            connection = db()
            section = path.removeprefix("/api/admin/")
            if section == "overview":
                result = {
                    "users": connection.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                    "freelancers": connection.execute("SELECT COUNT(*) FROM users WHERE role='freelancer'").fetchone()[0],
                    "projects": connection.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
                    "escrowTotal": connection.execute(
                        "SELECT COALESCE(SUM(amount),0) FROM escrow"
                    ).fetchone()[0],
                    "recentUsers": rows_to_list(connection.execute(
                        "SELECT id,name,email,role,status,created_at FROM users ORDER BY id DESC LIMIT 6"
                    ).fetchall()),
                    "recentPortfolios": rows_to_list(connection.execute(
                        """SELECT p.id,p.title,p.category,p.visibility,f.name AS author
                           FROM portfolios p LEFT JOIN freelancers f ON f.id=p.freelancer_id
                           ORDER BY p.id DESC LIMIT 6"""
                    ).fetchall()),
                }
            elif section == "users":
                result = {"items": rows_to_list(connection.execute(
                    "SELECT id,name,email,role,status,created_at FROM users ORDER BY id DESC"
                ).fetchall())}
            elif section == "portfolios":
                result = {"items": rows_to_list(connection.execute(
                    """SELECT p.id,p.title,p.category,p.visibility,p.likes,f.name AS author
                       FROM portfolios p LEFT JOIN freelancers f ON f.id=p.freelancer_id
                       ORDER BY p.id DESC"""
                ).fetchall())}
            elif section == "projects":
                result = {"items": rows_to_list(connection.execute(
                    """SELECT p.id,p.title,p.status,p.progress,
                              COALESCE(e.amount,0) AS escrow_amount,
                              COALESCE(e.status,'none') AS escrow_status
                       FROM projects p LEFT JOIN escrow e ON e.project_id=p.id
                       ORDER BY p.id DESC"""
                ).fetchall())}
            elif section == "disputes":
                result = {"items": rows_to_list(connection.execute(
                    """SELECT d.id,d.project_id,d.reason,d.status,d.resolution,d.created_at,
                              p.title AS project_title,u.name AS reporter
                       FROM disputes d JOIN projects p ON p.id=d.project_id
                       JOIN users u ON u.id=d.reporter_id
                       ORDER BY d.id DESC"""
                ).fetchall())}
            elif section == "payouts":
                result = {"items": rows_to_list(connection.execute(
                    """SELECT po.id,po.amount,po.status,po.created_at,
                              f.name AS freelancer
                       FROM payouts po JOIN freelancers f ON f.id=po.freelancer_id
                       ORDER BY po.id DESC"""
                ).fetchall())}
            else:
                connection.close()
                return self.send_json(404, {"error": "Không tìm thấy mục quản trị"})
            connection.close()
            return self.send_json(200, result)

        if path == "/api/portfolios":
            query = parse_qs(parsed.query)
            category = query.get("category", ["all"])[0]
            connection = db()
            if category == "all":
                rows = connection.execute(
                    "SELECT p.*, f.name AS author, f.initials FROM portfolios p LEFT JOIN freelancers f ON f.id=p.freelancer_id WHERE p.visibility='public' ORDER BY p.id"
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT p.*, f.name AS author, f.initials FROM portfolios p LEFT JOIN freelancers f ON f.id=p.freelancer_id WHERE p.category=? AND p.visibility='public' ORDER BY p.id",
                    (category,),
                ).fetchall()
            connection.close()
            return self.send_json(200, {"items": rows_to_list(rows)})

        if path == "/api/freelancers":
            query = parse_qs(parsed.query)
            search = query.get("search", [""])[0].strip().lower()
            connection = db()
            if search:
                rows = connection.execute(
                    """SELECT f.id,f.name,f.role,f.initials,f.rating,f.hourly_rate,f.bio
                       FROM freelancers f LEFT JOIN users u ON u.id=f.user_id
                       WHERE (f.user_id IS NULL OR u.status='active')
                         AND (lower(f.name) LIKE ? OR lower(f.role) LIKE ?)
                       ORDER BY rating DESC""",
                    (f"%{search}%", f"%{search}%"),
                ).fetchall()
            else:
                rows = connection.execute(
                    """SELECT f.id,f.name,f.role,f.initials,f.rating,f.hourly_rate,f.bio
                       FROM freelancers f LEFT JOIN users u ON u.id=f.user_id
                       WHERE f.user_id IS NULL OR u.status='active'
                       ORDER BY f.rating DESC"""
                ).fetchall()
            connection.close()
            return self.send_json(200, {"items": rows_to_list(rows)})

        if path.startswith("/api/freelancers/"):
            freelancer_id = path.removeprefix("/api/freelancers/")
            if not freelancer_id.isdecimal():
                return self.send_json(400, {"error": "Mã Freelancer không hợp lệ"})
            connection = db()
            row = connection.execute(
                """SELECT f.id,f.name,f.role AS field,f.initials,f.rating,f.bio,
                          COALESCE(p.linkedin_url,'') AS linkedin_url,
                          COALESCE(p.behance_url,'') AS behance_url,
                          COALESCE(p.dribbble_url,'') AS dribbble_url,
                          COALESCE(p.instagram_url,'') AS instagram_url
                   FROM freelancers f
                   LEFT JOIN account_profiles p ON p.user_id=f.user_id
                   LEFT JOIN users u ON u.id=f.user_id
                   WHERE f.id=? AND (f.user_id IS NULL OR u.status='active')""",
                (freelancer_id,),
            ).fetchone()
            if not row:
                connection.close()
                return self.send_json(404, {"error": "Không tìm thấy hồ sơ Freelancer"})
            profile = dict(row)
            for field in ("linkedin_url", "behance_url", "dribbble_url", "instagram_url"):
                if not valid_http_url(profile[field]):
                    profile[field] = ""
            public_projects = rows_to_list(connection.execute(
                """SELECT id,title,category,description,image,likes
                   FROM portfolios
                   WHERE freelancer_id=? AND visibility='public'
                   ORDER BY id DESC""",
                (freelancer_id,),
            ).fetchall())
            connection.close()
            return self.send_json(200, {"item": profile, "projects": public_projects})

        if path == "/api/customer/projects":
            customer = self.require_customer()
            if not customer:
                return
            connection = db()
            projects = rows_to_list(connection.execute(
                """SELECT p.id,p.title,p.status,p.progress,r.deadline,r.created_at AS requested_at,
                          COALESCE(e.amount,0) AS escrow_amount,
                          COALESCE(e.status,'none') AS escrow_status
                   FROM projects p
                   JOIN contracts c ON c.id=p.contract_id
                   JOIN project_requests r ON r.id=c.request_id
                   LEFT JOIN escrow e ON e.project_id=p.id
                   WHERE r.customer_id=? AND r.status='accepted' AND c.signed_at IS NOT NULL
                   ORDER BY p.id DESC""",
                (customer["id"],),
            ).fetchall())
            if projects:
                placeholders = ",".join("?" for _ in projects)
                task_rows = connection.execute(
                    f"""SELECT project_id,id,title,description,category,status
                        FROM tasks WHERE project_id IN ({placeholders}) ORDER BY id""",
                    [project["id"] for project in projects],
                ).fetchall()
                tasks_by_project = {project["id"]: [] for project in projects}
                for task in task_rows:
                    tasks_by_project[task["project_id"]].append({
                        "id": task["id"],
                        "title": task["title"],
                        "description": task["description"],
                        "category": task["category"],
                        "status": task["status"],
                    })
                for project in projects:
                    project["tasks"] = tasks_by_project[project["id"]]
            connection.close()
            return self.send_json(200, {"items": projects})

        if path == "/api/tasks":
            if not self.require_freelancer():
                return
            connection = db()
            rows = connection.execute("SELECT * FROM tasks ORDER BY id").fetchall()
            connection.close()
            return self.send_json(200, {"items": rows_to_list(rows)})

        if path == "/api/notifications":
            user = self.current_user()
            connection = db()
            if user:
                rows = connection.execute(
                    "SELECT * FROM notifications WHERE user_id=? OR user_id IS NULL ORDER BY id DESC LIMIT 20",
                    (user["id"],),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM notifications WHERE user_id IS NULL ORDER BY id DESC LIMIT 20"
                ).fetchall()
            connection.close()
            return self.send_json(200, {"items": rows_to_list(rows)})

        if path.startswith("/"):
            file_path = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
            if os.path.commonpath([ROOT, file_path]) != ROOT:
                return self.send_json(403, {"error": "Forbidden"})
            if path == "/":
                file_path = os.path.join(ROOT, "index.html")
            if os.path.isfile(file_path):
                content_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
                with open(file_path, "rb") as file:
                    body = file.read()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
        return self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        data = self.read_json()

        if path in ("/api/auth/register", "/api/auth/signup"):
            name = str(data.get("name", "")).strip()
            email = str(data.get("email", "")).strip().lower()
            password = str(data.get("password", ""))
            confirm_password = str(data.get("confirm_password", ""))
            role = str(data.get("role", "customer")).lower()
            if not name or not email or len(password) < 8:
                return self.send_json(400, {"error": "Tên, email và mật khẩu tối thiểu 8 ký tự là bắt buộc"})
            if password != confirm_password:
                return self.send_json(400, {"error": "Mật khẩu nhập lại không khớp"})
            if role not in ("customer", "freelancer"):
                role = "customer"
            digest, salt = hash_password(password)
            connection = db()
            try:
                cursor = connection.execute(
                    "INSERT INTO users(name,email,password_hash,password_salt,role) VALUES (?, ?, ?, ?, ?)",
                    (name, email, digest, salt, role),
                )
                if role == "freelancer":
                    connection.execute(
                        """INSERT INTO freelancers(user_id,name,role,initials)
                           VALUES (?, ?, 'Chưa cập nhật lĩnh vực', ?)""",
                        (cursor.lastrowid, name, name_initials(name)),
                    )
                connection.commit()
                user = connection.execute("SELECT * FROM users WHERE id=?", (cursor.lastrowid,)).fetchone()
            except sqlite3.IntegrityError:
                connection.close()
                return self.send_json(409, {"error": "Email đã tồn tại"})
            connection.close()
            return self.send_json(201, {"token": create_token(user), "user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]}})

        if path in ("/api/auth/login", "/api/auth/signin"):
            email = str(data.get("email", "")).strip().lower()
            password = str(data.get("password", ""))
            connection = db()
            user = connection.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            connection.close()
            if not user:
                return self.send_json(401, {"error": "Email hoặc mật khẩu không đúng"})
            if user["status"] != "active":
                return self.send_json(403, {"error": "Tài khoản đã bị khóa"})
            digest, _ = hash_password(password, user["password_salt"])
            if not hmac.compare_digest(digest, user["password_hash"]):
                return self.send_json(401, {"error": "Email hoặc mật khẩu không đúng"})
            return self.send_json(200, {"token": create_token(user), "user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]}})

        if path == "/api/profile/password":
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Vui lòng đăng nhập lại"})
            if user["role"] == "admin":
                return self.send_json(403, {"error": "Tài khoản Quản trị chỉ được cập nhật thông tin cá nhân"})
            current_password = str(data.get("current_password", ""))
            new_password = str(data.get("new_password", ""))
            confirm_password = str(data.get("confirm_password", ""))
            if len(new_password) < 8:
                return self.send_json(400, {"error": "Mật khẩu mới phải có ít nhất 8 ký tự"})
            if new_password != confirm_password:
                return self.send_json(400, {"error": "Mật khẩu mới nhập lại không khớp"})
            connection = db()
            record = connection.execute(
                "SELECT password_hash,password_salt FROM users WHERE id=?",
                (user["id"],),
            ).fetchone()
            current_hash, _ = hash_password(current_password, record["password_salt"])
            if not hmac.compare_digest(current_hash, record["password_hash"]):
                connection.close()
                return self.send_json(400, {"error": "Mật khẩu hiện tại không đúng"})
            password_hash, password_salt = hash_password(new_password)
            connection.execute(
                "UPDATE users SET password_hash=?,password_salt=? WHERE id=?",
                (password_hash, password_salt, user["id"]),
            )
            connection.commit()
            connection.close()
            return self.send_json(200, {"message": "Đổi mật khẩu thành công"})

        if path == "/api/requests":
            user = self.current_user()
            title = str(data.get("title", data.get("name", ""))).strip()
            if not title:
                return self.send_json(400, {"error": "Tên dự án là bắt buộc"})
            connection = db()
            customer_id = user["id"] if user else None
            cursor = connection.execute(
                "INSERT INTO project_requests(customer_id,freelancer_id,title,description,budget,deadline,status) VALUES (?, ?, ?, ?, ?, ?, 'pending')",
                (customer_id, data.get("freelancer_id"), title, data.get("description"), data.get("budget"), data.get("deadline")),
            )
            request_id = cursor.lastrowid
            connection.execute(
                "INSERT INTO notifications(user_id,message) VALUES (?, ?)",
                (None, f"Yêu cầu mới: {title}"),
            )
            connection.commit()
            row = connection.execute("SELECT * FROM project_requests WHERE id=?", (request_id,)).fetchone()
            connection.close()
            return self.send_json(201, {"item": dict(row)})

        if path == "/api/payments/simulate":
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Vui lòng đăng nhập"})
            request_id = data.get("project_request_id")
            amount = int(data.get("amount", 0))
            provider = str(data.get("provider", "demo"))
            if amount <= 0:
                return self.send_json(400, {"error": "Số tiền không hợp lệ"})
            connection = db()
            cursor = connection.execute(
                "INSERT INTO payments(project_request_id,amount,status,provider) VALUES (?, ?, 'success', ?)",
                (request_id, amount, provider),
            )
            connection.execute(
                "INSERT INTO notifications(user_id,message) VALUES (?, ?)",
                (user["id"], f"Thanh toán mô phỏng thành công: {amount:,} VNĐ"),
            )
            connection.commit()
            row = connection.execute("SELECT * FROM payments WHERE id=?", (cursor.lastrowid,)).fetchone()
            connection.close()
            return self.send_json(201, {"item": dict(row)})

        return self.send_json(404, {"error": "Not found"})

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/profile":
            user = self.current_user()
            if not user:
                return self.send_json(401, {"error": "Vui lòng đăng nhập lại"})
            data = self.read_json()
            profile_fields = {
                "phone", "bank_name", "bank_account_name", "bank_account_number",
                "wallet_provider", "wallet_account", "linkedin_url", "behance_url",
                "dribbble_url", "instagram_url",
            }
            allowed_fields = {"name", "email"}
            if user["role"] in ("customer", "freelancer"):
                allowed_fields.update(profile_fields - {
                    "linkedin_url", "behance_url", "dribbble_url", "instagram_url",
                })
            if user["role"] == "freelancer":
                allowed_fields.update({
                    "linkedin_url", "behance_url", "dribbble_url", "instagram_url",
                    "profession",
                })
            unsupported = set(data) - allowed_fields
            if unsupported:
                return self.send_json(
                    403,
                    {"error": "Vai trò tài khoản không được phép cập nhật các trường này"},
                )

            name = str(data.get("name", "")).strip()
            email = str(data.get("email", "")).strip().lower()
            if not name or len(name) > 120:
                return self.send_json(400, {"error": "Họ tên là bắt buộc và tối đa 120 ký tự"})
            if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                return self.send_json(400, {"error": "Địa chỉ email không hợp lệ"})

            values = {}
            profession = None
            if user["role"] in ("customer", "freelancer"):
                connection = db()
                connection.execute(
                    "INSERT OR IGNORE INTO account_profiles(user_id) VALUES (?)",
                    (user["id"],),
                )
                current_profile = connection.execute(
                    "SELECT * FROM account_profiles WHERE user_id=?",
                    (user["id"],),
                ).fetchone()
                for field in allowed_fields & profile_fields:
                    value = data.get(field, current_profile[field] or "")
                    if not isinstance(value, str):
                        connection.close()
                        return self.send_json(400, {"error": f"Trường {field} không hợp lệ"})
                    value = value.strip()
                    max_length = 320 if field.endswith("_url") else 120
                    if len(value) > max_length:
                        connection.close()
                        return self.send_json(400, {"error": f"Trường {field} vượt quá độ dài cho phép"})
                    values[field] = value

                if user["role"] == "freelancer":
                    freelancer = connection.execute(
                        "SELECT id,role FROM freelancers WHERE user_id=?",
                        (user["id"],),
                    ).fetchone()
                    if not freelancer:
                        cursor = connection.execute(
                            """INSERT INTO freelancers(user_id,name,role,initials)
                               VALUES (?, ?, 'Chưa cập nhật lĩnh vực', ?)""",
                            (user["id"], name, name_initials(name)),
                        )
                        freelancer_id = cursor.lastrowid
                        current_profession = "Chưa cập nhật lĩnh vực"
                    else:
                        freelancer_id = freelancer["id"]
                        current_profession = freelancer["role"]
                    profession = data.get("profession", current_profession)
                    if not isinstance(profession, str) or len(profession.strip()) > 120:
                        connection.close()
                        return self.send_json(400, {"error": "Lĩnh vực chuyên môn tối đa 120 ký tự"})
                    profession = profession.strip() or "Chưa cập nhật lĩnh vực"

                bank_fields = ("bank_name", "bank_account_name", "bank_account_number")
                if any(values[field] for field in bank_fields) and not all(values[field] for field in bank_fields):
                    connection.close()
                    return self.send_json(400, {"error": "Vui lòng nhập đầy đủ ngân hàng, tên chủ tài khoản và số tài khoản"})
                if bool(values["wallet_provider"]) != bool(values["wallet_account"]):
                    connection.close()
                    return self.send_json(400, {"error": "Vui lòng nhập cả ví điện tử và tài khoản ví"})
                if user["role"] == "freelancer":
                    invalid_links = [
                        field for field in ("linkedin_url", "behance_url", "dribbble_url", "instagram_url")
                        if not valid_http_url(values[field])
                    ]
                    if invalid_links:
                        connection.close()
                        return self.send_json(400, {"error": "Liên kết mạng xã hội phải là URL http hoặc https hợp lệ"})
            else:
                connection = db()

            try:
                connection.execute(
                    "UPDATE users SET name=?,email=? WHERE id=?",
                    (name, email, user["id"]),
                )
                if values:
                    assignments = ",".join(f"{field}=?" for field in values)
                    connection.execute(
                        f"UPDATE account_profiles SET {assignments},updated_at=CURRENT_TIMESTAMP WHERE user_id=?",
                        (*values.values(), user["id"]),
                    )
                if profession is not None:
                    connection.execute(
                        "UPDATE freelancers SET name=?,role=?,initials=? WHERE id=?",
                        (name, profession, name_initials(name), freelancer_id),
                    )
                connection.commit()
            except sqlite3.IntegrityError:
                connection.close()
                return self.send_json(409, {"error": "Email này đã được sử dụng"})
            connection.close()
            return self.send_json(200, {"item": {
                "id": user["id"], "name": name, "email": email, "role": user["role"],
            }})

        if path.startswith("/api/admin/"):
            admin = self.require_admin()
            if not admin:
                return
            data = self.read_json()
            parts = path.strip("/").split("/")
            if len(parts) != 5 or parts[:2] != ["api", "admin"]:
                return self.send_json(404, {"error": "Không tìm thấy thao tác quản trị"})
            try:
                item_id = int(parts[3])
            except ValueError:
                return self.send_json(400, {"error": "Mã nội dung không hợp lệ"})
            section, field = parts[2], parts[4]
            allowed = {
                ("users", "status"): ("active", "suspended"),
                ("portfolios", "visibility"): ("public", "private"),
                ("projects", "status"): ("active", "paused", "completed"),
                ("disputes", "status"): ("open", "resolved"),
                ("payouts", "status"): ("approved", "rejected"),
            }
            if (section, field) not in allowed:
                return self.send_json(404, {"error": "Không tìm thấy thao tác quản trị"})
            value = str(data.get(field, ""))
            if value not in allowed[(section, field)]:
                return self.send_json(400, {"error": "Trạng thái không hợp lệ"})

            connection = db()
            table_names = {
                "users": "users",
                "portfolios": "portfolios",
                "projects": "projects",
                "disputes": "disputes",
                "payouts": "payouts",
            }
            table = table_names[section]
            current = connection.execute(
                f"SELECT * FROM {table} WHERE id=?", (item_id,)
            ).fetchone()
            if not current:
                connection.close()
                return self.send_json(404, {"error": "Không tìm thấy nội dung"})
            if section == "users":
                if item_id == admin["id"] and value == "suspended":
                    connection.close()
                    return self.send_json(400, {"error": "Không thể khóa tài khoản đang đăng nhập"})
                if current["role"] == "admin" and current["status"] == "active" and value == "suspended":
                    active_admins = connection.execute(
                        "SELECT COUNT(*) FROM users WHERE role='admin' AND status='active'"
                    ).fetchone()[0]
                    if active_admins <= 1:
                        connection.close()
                        return self.send_json(409, {"error": "Cần duy trì ít nhất một quản trị viên đang hoạt động"})
                connection.execute("UPDATE users SET status=? WHERE id=?", (value, item_id))
            elif section == "portfolios":
                connection.execute("UPDATE portfolios SET visibility=? WHERE id=?", (value, item_id))
            elif section == "projects":
                connection.execute("UPDATE projects SET status=? WHERE id=?", (value, item_id))
            elif section == "disputes":
                resolution = str(data.get("resolution", "")).strip()
                if value == "resolved" and not resolution:
                    resolution = "Đã xử lý bởi Quản trị viên"
                connection.execute(
                    "UPDATE disputes SET status=?,resolution=?,resolved_by=? WHERE id=?",
                    (value, resolution if value == "resolved" else None,
                     admin["id"] if value == "resolved" else None, item_id),
                )
            else:
                connection.execute(
                    "UPDATE payouts SET status=?,reviewed_by=? WHERE id=?",
                    (value, admin["id"], item_id),
                )
            connection.execute(
                "INSERT INTO audit_logs(actor_id,action,entity,entity_id,details) VALUES (?, ?, ?, ?, ?)",
                (admin["id"], f"admin_{field}", section, item_id,
                 json.dumps({field: value}, ensure_ascii=False)),
            )
            connection.commit()
            updated = connection.execute(
                f"SELECT * FROM {table} WHERE id=?", (item_id,)
            ).fetchone()
            connection.close()
            return self.send_json(200, {"item": dict(updated)})
        if path.startswith("/api/tasks/") and path.endswith("/status"):
            if not self.require_freelancer():
                return
            task_id = path.split("/")[-2]
            data = self.read_json()
            status = data.get("status")
            if status not in ("todo", "doing", "review", "done"):
                return self.send_json(400, {"error": "Trạng thái không hợp lệ"})
            connection = db()
            connection.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))
            connection.commit()
            row = connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            connection.close()
            if not row:
                return self.send_json(404, {"error": "Không tìm thấy công việc"})
            return self.send_json(200, {"item": dict(row)})
        return self.send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        print(f"[PortFlow] {format % args}")


if __name__ == "__main__":
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"PortFlow backend: http://{HOST}:{PORT}")
    print(f"Database: {DB_PATH}")
    server.serve_forever()
