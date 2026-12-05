import base64
import hashlib
import io
import json
import os
import random
import smtplib
import sqlite3
import urllib.parse
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from urllib.parse import quote
import pandas as pd
from PIL import Image
from fpdf import FPDF
from gtts import gTTS

DB_PATH = "vyaparflow.db"

DEFAULT_SHOPS = [
    ("SHP-HW", "Sri Durga Hardware & Electricals", "Hardware & Electrical", "Moodbidri", "9845011111", "hardware@vyaparflow.in", "sridurgahardware@oksbi"),
    ("SHP-FL", "Tulunadu Pushpa Bhandara", "Fresh Flowers & Garlands", "Mangalore", "9845022222", "flowers@vyaparflow.in", "tulunaduflowers@okicici"),
    ("SHP-BK", "Karavali Hot Bakery", "Bakery & Sweets", "Moodbidri", "9845033333", "bakery@vyaparflow.in", "karavalibakery@okhdfcbank"),
]

DEFAULT_INVENTORY = [
    # Shop 1: Hardware & Electricals
    ("SHP-HW", "HW001", "Finolex 1.5 sq mm Copper Wire 90m", "Wiring", "coil", 1450.0, 18.0, 24),
    ("SHP-HW", "HW002", "Havells 16A Modular Switch", "Switches", "piece", 115.0, 18.0, 85),
    ("SHP-HW", "HW003", "Havells 32A DP MCB", "Switchgear", "piece", 420.0, 18.0, 0),
    ("SHP-HW", "HW004", "Anchor Roma 5-Pin Socket 6A", "Switches", "piece", 140.0, 18.0, 40),
    ("SHP-HW", "HW005", "25mm PVC Conduit Pipe 3m", "Conduit", "length", 95.0, 18.0, 60),
    ("SHP-HW", "HW007", "9W LED B22 Bulb Cool White", "Lighting", "piece", 85.0, 12.0, 150),
    ("SHP-HW", "HW008", "20W LED Tube Light Batten 4ft", "Lighting", "piece", 260.0, 12.0, 2),
    ("SHP-HW", "HW009", "1200mm Ceiling Fan White", "Fans", "piece", 1650.0, 18.0, 11),
    ("SHP-HW", "HW012", "PTFE Thread Seal Tape", "Plumbing", "roll", 25.0, 18.0, 95),
    ("SHP-HW", "HW014", "6mm Nylon Wall Plug Pack 100", "Fasteners", "box", 60.0, 18.0, 45),
    # Shop 2: Flower Mart
    ("SHP-FL", "FL001", "Mangalore Mallige (Jasmine)", "Loose Flowers", "atte", 520.0, 0.0, 30),
    ("SHP-FL", "FL002", "Yellow Marigold (Chendu Hoovu)", "Loose Flowers", "kg", 140.0, 0.0, 45),
    ("SHP-FL", "FL003", "Orange Marigold Garland (5ft)", "Garlands", "piece", 280.0, 0.0, 18),
    ("SHP-FL", "FL004", "Red Rose Petals Fresh", "Loose Flowers", "kg", 220.0, 0.0, 3),
    ("SHP-FL", "FL005", "Sevanthi (Chrysanthemum) White", "Loose Flowers", "kg", 190.0, 0.0, 25),
    ("SHP-FL", "FL006", "Wedding Special Rose & Mallige Mala", "Garlands", "pair", 1450.0, 0.0, 4),
    ("SHP-FL", "FL007", "Sacred Lotus Bunch (10 pcs)", "Pooja Items", "bunch", 250.0, 0.0, 0),
    ("SHP-FL", "FL008", "Fresh Banana Leaves (Bundle 25)", "Pooja Items", "bundle", 120.0, 0.0, 40),
    # Shop 3: Bakery & Sweets
    ("SHP-BK", "BK001", "Black Forest Cake 1kg", "Cakes", "piece", 650.0, 18.0, 4),
    ("SHP-BK", "BK002", "Fresh Pineapple Pastry", "Pastries", "piece", 65.0, 18.0, 2),
    ("SHP-BK", "BK003", "Mangalore Buns (Pack of 4)", "Snacks", "pack", 45.0, 5.0, 35),
    ("SHP-BK", "BK004", "Hot Egg Puff", "Puffs & Savouries", "piece", 22.0, 5.0, 50),
    ("SHP-BK", "BK005", "Veg Puff", "Puffs & Savouries", "piece", 18.0, 5.0, 0),
    ("SHP-BK", "BK006", "Dilpasand (Coconut Puff)", "Sweets & Bakes", "piece", 35.0, 5.0, 25),
    ("SHP-BK", "BK007", "Milk Bread Loaf 400g", "Breads", "loaf", 42.0, 0.0, 30),
]

DEFAULT_ORDERS = [
    (
        "ORD-110412", "SHP-HW", "2026-11-10 11:15:00", "Kiran Electricals", "9845011101", "Normal",
        "APPROVED", "PAID (UPI)", 2900.0, 522.0, 3422.0, 5.2,
        json.dumps([{"item_name": "Finolex 1.5 sq mm Copper Wire 90m", "unit": "coil", "approved_qty": 2, "unit_price": 1450.0, "gst_percent": 18.0}]),
        "Gemini (gemini-3.5-flash-lite)", "8A1F4C92E01B3D74"
    ),
    (
        "ORD-112208", "SHP-HW", "2026-11-23 16:40:00", "Alva Builders", "9845011102", "Urgent",
        "APPROVED", "PAID (UPI)", 3300.0, 594.0, 3894.0, 7.2,
        json.dumps([{"item_name": "1200mm Ceiling Fan White", "unit": "piece", "approved_qty": 2, "unit_price": 1650.0, "gst_percent": 18.0}]),
        "Gemini (gemini-3.5-flash-lite)", "3E9B7D10A54C8F21"
    ),
    (
        "ORD-120115", "SHP-HW", "2026-12-02 10:20:00", "Prabhu Contractors", "9845011103", "Normal",
        "APPROVED", "CREDIT (UDHAAR)", 4350.0, 783.0, 5133.0, 7.2,
        json.dumps([{"item_name": "Finolex 1.5 sq mm Copper Wire 90m", "unit": "coil", "approved_qty": 3, "unit_price": 1450.0, "gst_percent": 18.0}]),
        "Gemini (gemini-3.5-flash-lite)", "9C4D2E81B73A60F5"
    ),
    (
        "ORD-110930", "SHP-FL", "2026-11-14 08:30:00", "Sri Venkataramana Temple", "9845022201", "Urgent",
        "APPROVED", "PAID (UPI)", 2600.0, 0.0, 2600.0, 5.2,
        json.dumps([{"item_name": "Mangalore Mallige (Jasmine)", "unit": "atte", "approved_qty": 5, "unit_price": 520.0, "gst_percent": 0.0}]),
        "Gemini (gemini-3.5-flash-lite)", "4B7E1A93D20C5F88"
    ),
    (
        "ORD-120210", "SHP-FL", "2026-12-01 09:10:00", "Hegde Wedding Hall", "9845022202", "Urgent",
        "APPROVED", "CREDIT (UDHAAR)", 3420.0, 0.0, 3420.0, 7.2,
        json.dumps([
            {"item_name": "Wedding Special Rose & Mallige Mala", "unit": "pair", "approved_qty": 2, "unit_price": 1450.0, "gst_percent": 0.0},
            {"item_name": "Mangalore Mallige (Jasmine)", "unit": "atte", "approved_qty": 1, "unit_price": 520.0, "gst_percent": 0.0},
        ]),
        "Gemini (gemini-3.5-flash-lite)", "6D2F8A14C93E7B01"
    ),
    (
        "ORD-111845", "SHP-BK", "2026-11-19 17:05:00", "St. Jude School Event", "9845033301", "Normal",
        "APPROVED", "PAID (UPI)", 1300.0, 234.0, 1534.0, 5.2,
        json.dumps([{"item_name": "Black Forest Cake 1kg", "unit": "piece", "approved_qty": 2, "unit_price": 650.0, "gst_percent": 18.0}]),
        "Gemini (gemini-3.5-flash-lite)", "1F8C3D72A94B6E10"
    ),
    (
        "ORD-120318", "SHP-BK", "2026-12-03 12:30:00", "Kamath Catering", "9845033302", "Urgent",
        "APPROVED", "PAID (UPI)", 1750.0, 250.0, 2000.0, 7.2,
        json.dumps([
            {"item_name": "Black Forest Cake 1kg", "unit": "piece", "approved_qty": 2, "unit_price": 650.0, "gst_percent": 18.0},
            {"item_name": "Mangalore Buns (Pack of 4)", "unit": "pack", "approved_qty": 10, "unit_price": 45.0, "gst_percent": 5.0},
        ]),
        "Gemini (gemini-3.5-flash-lite)", "5A9E2C47F18D3B62"
    ),
]


# ==============================================================================
# PURE-PYTHON OFFLINE UPI QR CODE GENERATOR
# ==============================================================================
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_encode(data: list[int], nsym: int) -> list[int]:
    g = [1]
    for i in range(nsym):
        ng = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            ng[j] ^= c
            ng[j + 1] ^= _gf_mul(c, _GF_EXP[i])
        g = ng
    res = list(data) + [0] * nsym
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(g)):
                res[i + j] ^= _gf_mul(g[j], coef)
    return res[len(data):]


_QR_VERSIONS = [
    (1, 21, 26, 7, []),
    (2, 25, 44, 10, [6, 18]),
    (3, 29, 70, 15, [6, 22]),
    (4, 33, 100, 20, [6, 26]),
    (5, 37, 134, 26, [6, 30]),
]


def generate_upi_qr_png(upi_id: str, shop_name: str, amount: float, order_id: str, scale: int = 7) -> tuple[bytes, str]:
    clean_upi = (upi_id or "vyaparflow@oksbi").strip()
    short_name = quote((shop_name or "VyaparFlow")[:22])
    upi_uri = f"upi://pay?pa={clean_upi}&pn={short_name}&am={amount:.2f}&cu=INR&tn={order_id}"
    raw = upi_uri.encode("utf-8")

    chosen = _QR_VERSIONS[-1]
    for ver, size, tot_cw, ec_cw, align in _QR_VERSIONS:
        if len(raw) + 2 <= (tot_cw - ec_cw):
            chosen = (ver, size, tot_cw, ec_cw, align)
            break

    _, size, tot_cw, ec_cw, align = chosen
    data_cw = tot_cw - ec_cw
    raw = raw[: data_cw - 2]

    bits = [0, 1, 0, 0]
    for b in range(7, -1, -1):
        bits.append((len(raw) >> b) & 1)
    for byte in raw:
        for b in range(7, -1, -1):
            bits.append((byte >> b) & 1)
    bits.extend([0] * min(4, data_cw * 8 - len(bits)))
    while len(bits) % 8 != 0:
        bits.append(0)

    cw = []
    for i in range(0, len(bits), 8):
        val = 0
        for b in bits[i : i + 8]:
            val = (val << 1) | b
        cw.append(val)

    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(cw) < data_cw:
        cw.append(pad_bytes[idx % 2])
        idx += 1

    all_cw = cw + _rs_encode(cw, ec_cw)
    all_bits = [(byte >> b) & 1 for byte in all_cw for b in range(7, -1, -1)]

    grid = [[0] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def set_mod(r: int, c: int, val: bool, is_func: bool = True) -> None:
        if 0 <= r < size and 0 <= c < size:
            grid[r][c] = 1 if val else 0
            if is_func:
                func[r][c] = True

    for fr, fc in [(0, 0), (0, size - 7), (size - 7, 0)]:
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r <= 6 and 0 <= c <= 6:
                    dark = r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4)
                    set_mod(fr + r, fc + c, dark)
                else:
                    set_mod(fr + r, fc + c, False)

    for ar in align:
        for ac in align:
            if func[ar][ac]:
                continue
            for r in range(-2, 3):
                for c in range(-2, 3):
                    set_mod(ar + r, ac + c, abs(r) == 2 or abs(c) == 2 or (r == 0 and c == 0))

    for i in range(8, size - 8):
        set_mod(6, i, i % 2 == 0)
        set_mod(i, 6, i % 2 == 0)

    set_mod(size - 8, 8, True)
    for i in range(9):
        if not func[8][i]:
            set_mod(8, i, False)
        if not func[i][8]:
            set_mod(i, 8, False)
    for i in range(8):
        if not func[8][size - 1 - i]:
            set_mod(8, size - 1 - i, False)
        if not func[size - 1 - i][8]:
            set_mod(size - 1 - i, 8, False)

    bit_idx = 0
    up = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r][c]:
                    bit = all_bits[bit_idx] if bit_idx < len(all_bits) else 0
                    bit_idx += 1
                    if (r + c) % 2 == 0:
                        bit ^= 1
                    grid[r][c] = bit
        up = not up
        col -= 2

    fmt = 0x77C4
    fmt_bits = [(fmt >> i) & 1 for i in range(14, -1, -1)]
    coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    coords2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8),
               (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
    for i in range(15):
        r1, c1 = coords1[i]
        r2, c2 = coords2[i]
        grid[r1][c1] = fmt_bits[i]
        grid[r2][c2] = fmt_bits[i]

    quiet = 4
    img_size = (size + 2 * quiet) * scale
    img = Image.new("RGB", (img_size, img_size), "white")
    px = img.load()
    for r in range(size):
        for c in range(size):
            if grid[r][c] == 1:
                for dy in range(scale):
                    for dx in range(scale):
                        px[(c + quiet) * scale + dx, (r + quiet) * scale + dy] = (15, 23, 42)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), upi_uri


# ==============================================================================
# DATABASE, OTP AUTH & OPERATIONS ENGINE
# ==============================================================================
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()

    inv_cols = [row[1] for row in conn.execute("PRAGMA table_info(inventory)").fetchall()]
    if inv_cols and "shop_id" not in inv_cols:
        conn.execute("DROP TABLE IF EXISTS inventory")
        conn.execute("DROP TABLE IF EXISTS orders")

    shop_cols = [row[1] for row in conn.execute("PRAGMA table_info(shops)").fetchall()]
    if shop_cols and "owner_pin" in shop_cols:
        conn.execute("DROP TABLE IF EXISTS shops")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS shops (
            shop_id TEXT PRIMARY KEY,
            shop_name TEXT UNIQUE,
            shop_type TEXT,
            city TEXT,
            owner_phone TEXT DEFAULT '',
            owner_email TEXT DEFAULT '',
            upi_id TEXT DEFAULT 'vyaparflow@oksbi'
        )
        """
    )
    shop_cols = [row[1] for row in conn.execute("PRAGMA table_info(shops)").fetchall()]
    if "upi_id" not in shop_cols:
        conn.execute("ALTER TABLE shops ADD COLUMN upi_id TEXT DEFAULT 'vyaparflow@oksbi'")
    if "owner_phone" not in shop_cols:
        conn.execute("ALTER TABLE shops ADD COLUMN owner_phone TEXT DEFAULT ''")
    if "owner_email" not in shop_cols:
        conn.execute("ALTER TABLE shops ADD COLUMN owner_email TEXT DEFAULT ''")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory (
            shop_id TEXT,
            item_id TEXT,
            item_name TEXT,
            category TEXT,
            unit TEXT,
            unit_price REAL,
            gst_percent REAL,
            stock_qty INTEGER,
            PRIMARY KEY (shop_id, item_id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            shop_id TEXT,
            timestamp TEXT,
            customer_name TEXT,
            customer_phone TEXT,
            urgency TEXT,
            status TEXT,
            payment_status TEXT DEFAULT 'UNPAID',
            subtotal REAL,
            gst_total REAL,
            grand_total REAL,
            time_saved_mins REAL,
            items_json TEXT,
            engine_used TEXT,
            audit_hash TEXT DEFAULT ''
        )
        """
    )
    ord_cols = [row[1] for row in conn.execute("PRAGMA table_info(orders)").fetchall()]
    if "payment_status" not in ord_cols:
        conn.execute("ALTER TABLE orders ADD COLUMN payment_status TEXT DEFAULT 'UNPAID'")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS complaints (
            complaint_id TEXT PRIMARY KEY,
            shop_id TEXT,
            order_id TEXT,
            timestamp TEXT,
            customer_name TEXT,
            item_name TEXT,
            defect_qty INTEGER,
            reason TEXT,
            resolution TEXT,
            refund_amount REAL,
            audit_hash TEXT
        )
        """
    )

    shop_count = conn.execute("SELECT COUNT(*) FROM shops").fetchone()[0]
    if shop_count == 0:
        conn.executemany(
            "INSERT INTO shops (shop_id, shop_name, shop_type, city, owner_phone, owner_email, upi_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            DEFAULT_SHOPS,
        )

    inv_count = conn.execute("SELECT COUNT(*) FROM inventory").fetchone()[0]
    if inv_count == 0:
        conn.executemany(
            "INSERT INTO inventory (shop_id, item_id, item_name, category, unit, unit_price, gst_percent, stock_qty) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            DEFAULT_INVENTORY,
        )

    ord_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    if ord_count == 0:
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, shop_id, timestamp, customer_name, customer_phone, urgency,
                status, payment_status, subtotal, gst_total, grand_total, time_saved_mins,
                items_json, engine_used, audit_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            DEFAULT_ORDERS,
        )

    conn.commit()
    conn.close()


def get_shops_df() -> pd.DataFrame:
    init_db()
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM shops ORDER BY shop_id", conn)
    conn.close()
    return df


def find_shop_by_contact(contact: str) -> dict | None:
    init_db()
    raw = contact.strip().lower()
    if not raw:
        return None
    digits = "".join(ch for ch in raw if ch.isdigit())
    last10 = digits[-10:] if len(digits) >= 10 else digits

    conn = get_conn()
    rows = conn.execute("SELECT * FROM shops").fetchall()
    conn.close()

    for r in rows:
        db_email = str(r["owner_email"] or "").strip().lower()
        db_digits = "".join(ch for ch in str(r["owner_phone"] or "") if ch.isdigit())
        db_last10 = db_digits[-10:] if len(db_digits) >= 10 else db_digits
        if "@" in raw and db_email and raw == db_email:
            return dict(r)
        if last10 and db_last10 and last10 == db_last10:
            return dict(r)
    return None


def dispatch_4digit_otp(contact: str, shop_name: str) -> tuple[str, str, bool]:
    """
    Sends a real 4-digit OTP via SMS (Twilio / Fast2SMS) for phone numbers,
    or via Gmail SMTP for email addresses. Falls back cleanly if keys are absent.
    """
    otp_code = f"{random.randint(1000, 9999)}"
    clean_contact = contact.strip()

    # 1. PHONE NUMBER PATH (Real SMS via Twilio or Fast2SMS if configured in .env)
    if "@" not in clean_contact:
        digits = "".join(ch for ch in clean_contact if ch.isdigit())
        last10 = digits[-10:] if len(digits) >= 10 else digits
        sms_text = f"Your VyaparFlow verification OTP for {shop_name} is {otp_code}. Do not share this code."

        tw_sid = os.getenv("TWILIO_SID", "").strip()
        tw_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
        tw_from = os.getenv("TWILIO_PHONE", "").strip()
        if tw_sid and tw_token and tw_from and len(last10) == 10:
            try:
                url = f"https://api.twilio.com/2010-04-01/Accounts/{tw_sid}/Messages.json"
                payload = urllib.parse.urlencode({
                    "To": f"+91{last10}",
                    "From": tw_from,
                    "Body": sms_text,
                }).encode("utf-8")
                auth_str = base64.b64encode(f"{tw_sid}:{tw_token}".encode("utf-8")).decode("utf-8")
                req = urllib.request.Request(url, data=payload, method="POST")
                req.add_header("Authorization", f"Basic {auth_str}")
                urllib.request.urlopen(req, timeout=8)
                return otp_code, f"Real 4-digit SMS OTP sent to +91 {last10} — check your phone messages.", True
            except Exception as e:
                return otp_code, f"SMS gateway notice ({e}) — use backup OTP below", False

        f2s_key = os.getenv("FAST2SMS_API_KEY", "").strip()
        if f2s_key and len(last10) == 10:
            try:
                url = "https://www.fast2sms.com/dev/bulkV2"
                body = json.dumps({
                    "route": "q",
                    "message": sms_text,
                    "language": "english",
                    "flash": 0,
                    "numbers": last10,
                }).encode("utf-8")
                req = urllib.request.Request(url, data=body, method="POST")
                req.add_header("authorization", f2s_key)
                req.add_header("Content-Type", "application/json")
                urllib.request.urlopen(req, timeout=8)
                return otp_code, f"Real 4-digit SMS OTP sent to +91 {last10} — check your phone messages.", True
            except Exception as e:
                return otp_code, f"Fast2SMS notice ({e}) — use backup OTP below", False

        return (
            otp_code,
            f"SMS Demo Mode for +91 {last10 or clean_contact} (add TWILIO_SID or FAST2SMS_API_KEY in .env for live SMS)",
            False,
        )

    # 2. EMAIL PATH (Fallback if user enters an email address)
    smtp_user = os.getenv("SMTP_EMAIL", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip().replace(" ", "")
    if smtp_user and smtp_pass:
        try:
            msg = EmailMessage()
            msg["Subject"] = f"VyaparFlow Verification OTP: {otp_code}"
            msg["From"] = smtp_user
            msg["To"] = clean_contact
            msg.set_content(f"Your 4-digit VyaparFlow verification OTP for {shop_name} is: {otp_code}")
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=8) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            return otp_code, f"Real 4-digit OTP sent to {clean_contact}", True
        except Exception:
            pass

    return otp_code, f"Email Demo Mode for {clean_contact}", False


def create_shop(shop_name: str, shop_type: str, city: str, owner_phone: str, owner_email: str, upi_id: str) -> str:
    init_db()
    shop_id = f"SHP-{datetime.now().strftime('%H%M%S')}"
    clean_upi = upi_id.strip() or f"{shop_name.lower().replace(' ', '')[:12]}@oksbi"
    conn = get_conn()
    conn.execute(
        "INSERT INTO shops (shop_id, shop_name, shop_type, city, owner_phone, owner_email, upi_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            shop_id,
            shop_name.strip(),
            shop_type.strip(),
            city.strip() or "Karnataka",
            owner_phone.strip(),
            owner_email.strip().lower(),
            clean_upi,
        ),
    )
    conn.execute(
        "INSERT INTO inventory (shop_id, item_id, item_name, category, unit, unit_price, gst_percent, stock_qty) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (shop_id, "ITM01", f"{shop_type.strip()} Sample SKU", "General", "unit", 100.0, 0.0, 20),
    )
    conn.commit()
    conn.close()
    return shop_id


def update_shop_upi(shop_id: str, upi_id: str) -> None:
    init_db()
    conn = get_conn()
    conn.execute("UPDATE shops SET upi_id = ? WHERE shop_id = ?", (upi_id.strip(), shop_id))
    conn.commit()
    conn.close()


def get_inventory_df(shop_id: str) -> pd.DataFrame:
    init_db()
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT item_id, item_name, category, unit, unit_price, gst_percent, stock_qty "
        "FROM inventory WHERE shop_id = ? ORDER BY item_id",
        conn,
        params=(shop_id,),
    )
    conn.close()
    return df


def get_low_stock_items(shop_id: str, threshold: int = 5) -> list[dict]:
    df = get_inventory_df(shop_id)
    low_df = df[df["stock_qty"] <= threshold]
    return low_df.to_dict(orient="records")


def update_daily_rates(shop_id: str, updated_df: pd.DataFrame) -> int:
    init_db()
    conn = get_conn()
    updated = 0
    for _, row in updated_df.iterrows():
        conn.execute(
            """
            UPDATE inventory
            SET unit_price = ?, gst_percent = ?, stock_qty = ?
            WHERE shop_id = ? AND item_id = ?
            """,
            (
                float(row["unit_price"]),
                float(row["gst_percent"]),
                int(row["stock_qty"]),
                shop_id,
                str(row["item_id"]),
            ),
        )
        updated += 1
    conn.commit()
    conn.close()
    return updated


def add_restock_items(shop_id: str, restock_items: list[dict]) -> list[str]:
    init_db()
    conn = get_conn()
    updated_notes = []
    for item in restock_items:
        name = str(item.get("item_name", "")).strip()
        add_qty = max(0, int(item.get("add_qty", 0) or 0))
        if not name or add_qty <= 0:
            continue
        cur = conn.execute(
            "SELECT stock_qty, unit FROM inventory WHERE shop_id = ? AND item_name = ?",
            (shop_id, name),
        ).fetchone()
        if cur:
            new_qty = int(cur["stock_qty"]) + add_qty
            conn.execute(
                "UPDATE inventory SET stock_qty = ? WHERE shop_id = ? AND item_name = ?",
                (new_qty, shop_id, name),
            )
            updated_notes.append(f"{name}: +{add_qty} {cur['unit']} (New Stock: {new_qty})")
    conn.commit()
    conn.close()
    return updated_notes


def import_inventory_csv(shop_id: str, csv_bytes: bytes) -> int:
    init_db()
    df = pd.read_csv(io.BytesIO(csv_bytes))
    required = {"item_id", "item_name", "category", "unit", "unit_price", "gst_percent", "stock_qty"}
    if not required.issubset(set(df.columns)):
        raise ValueError(f"CSV must contain columns: {', '.join(sorted(required))}")

    conn = get_conn()
    conn.execute("DELETE FROM inventory WHERE shop_id = ?", (shop_id,))
    for _, row in df.iterrows():
        conn.execute(
            "INSERT INTO inventory (shop_id, item_id, item_name, category, unit, unit_price, gst_percent, stock_qty) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                shop_id,
                str(row["item_id"]),
                str(row["item_name"]),
                str(row["category"]),
                str(row["unit"]),
                float(row["unit_price"]),
                float(row["gst_percent"]),
                int(row["stock_qty"]),
            ),
        )
    conn.commit()
    conn.close()
    return len(df)


def _find_best_substitute(inv_df: pd.DataFrame, target_row: pd.Series, min_needed: int = 1) -> dict | None:
    cat = str(target_row["category"])
    target_name = str(target_row["item_name"])
    same_cat = inv_df[
        (inv_df["category"] == cat)
        & (inv_df["item_name"] != target_name)
        & (inv_df["stock_qty"] >= max(1, min_needed))
    ]
    if same_cat.empty:
        same_cat = inv_df[
            (inv_df["category"] == cat)
            & (inv_df["item_name"] != target_name)
            & (inv_df["stock_qty"] > 0)
        ]
    if same_cat.empty:
        return None
    best = same_cat.sort_values("stock_qty", ascending=False).iloc[0]
    return {
        "item_name": str(best["item_name"]),
        "unit": str(best["unit"]),
        "unit_price": float(best["unit_price"]),
        "gst_percent": float(best["gst_percent"]),
        "stock_qty": int(best["stock_qty"]),
    }


def evaluate_order_items(shop_id: str, extracted_items: list[dict]) -> list[dict]:
    inv_df = get_inventory_df(shop_id)
    inv_map = {row["item_name"].strip().lower(): row for _, row in inv_df.iterrows()}

    evaluated = []
    for item in extracted_items:
        matched_name = str(item.get("matched_item_name", "")).strip()
        req_qty = max(1, int(item.get("quantity", 1) or 1))
        confidence = str(item.get("confidence", "High"))
        note = str(item.get("note", ""))

        row = inv_map.get(matched_name.lower())
        if row is None:
            evaluated.append(
                {
                    "raw_text": item.get("raw_text", matched_name),
                    "item_name": matched_name,
                    "unit": "unit",
                    "requested_qty": req_qty,
                    "approved_qty": 0,
                    "available_stock": 0,
                    "unit_price": 0.0,
                    "gst_percent": 0.0,
                    "status": "NEEDS REVIEW",
                    "issue": note or "Unmatched SKU — select valid catalog item",
                    "suggested_substitute": None,
                }
            )
            continue

        avail = int(row["stock_qty"])
        substitute = None
        if avail == 0:
            status = "OUT OF STOCK"
            app_qty = 0
            issue = "0 in stock — swap with recommended SKU or exclude"
            substitute = _find_best_substitute(inv_df, row, min_needed=req_qty)
        elif avail < req_qty:
            status = "LOW STOCK"
            app_qty = avail
            issue = f"Only {avail} {row['unit']}(s) available (requested {req_qty})"
            substitute = _find_best_substitute(inv_df, row, min_needed=req_qty)
        elif confidence == "Low":
            status = "NEEDS REVIEW"
            app_qty = req_qty
            issue = note or "Low extraction confidence — verify quantity"
        else:
            status = "OK"
            app_qty = req_qty
            issue = "In stock & verified"

        evaluated.append(
            {
                "raw_text": item.get("raw_text", matched_name),
                "item_name": row["item_name"],
                "unit": row["unit"],
                "requested_qty": req_qty,
                "approved_qty": app_qty,
                "available_stock": avail,
                "unit_price": float(row["unit_price"]),
                "gst_percent": float(row["gst_percent"]),
                "status": status,
                "issue": issue,
                "suggested_substitute": substitute,
            }
        )
    return evaluated


def calculate_totals(line_items: list[dict]) -> tuple[float, float, float, float]:
    subtotal = 0.0
    gst_total = 0.0
    for it in line_items:
        qty = int(it["approved_qty"])
        price = float(it["unit_price"])
        gst_pct = float(it["gst_percent"])
        line_sub = qty * price
        line_gst = line_sub * (gst_pct / 100.0)
        subtotal += line_sub
        gst_total += line_gst

    grand_total = subtotal + gst_total
    manual_mins = 3.5 + (2.0 * max(1, len(line_items)))
    saved_mins = round(max(1.5, manual_mins - 0.25), 1)
    return round(subtotal, 2), round(gst_total, 2), round(grand_total, 2), saved_mins


def compute_seal(order_id: str, customer_name: str, status: str, grand_total: float, items_serialized: str) -> str:
    raw_payload = f"{order_id}|{customer_name}|{status}|{grand_total:.2f}|{items_serialized}"
    return hashlib.sha256(raw_payload.encode("utf-8")).hexdigest()[:16].upper()


def finalize_order(
    shop_id: str,
    customer_name: str,
    customer_phone: str,
    urgency: str,
    status: str,
    line_items: list[dict],
    engine_used: str,
) -> tuple[str, str]:
    init_db()
    order_id = f"ORD-{datetime.now().strftime('%H%M%S')}"
    subtotal, gst_total, grand_total, saved_mins = calculate_totals(line_items)
    items_serialized = json.dumps(line_items, sort_keys=True)
    audit_hash = compute_seal(order_id, customer_name, status, grand_total, items_serialized)
    pay_status = "UNPAID" if status == "APPROVED" else "N/A"

    conn = get_conn()
    if status == "APPROVED":
        for it in line_items:
            qty = int(it["approved_qty"])
            if qty > 0:
                conn.execute(
                    "UPDATE inventory SET stock_qty = MAX(0, stock_qty - ?) WHERE shop_id = ? AND item_name = ?",
                    (qty, shop_id, it["item_name"]),
                )

    conn.execute(
        """
        INSERT INTO orders (
            order_id, shop_id, timestamp, customer_name, customer_phone, urgency,
            status, payment_status, subtotal, gst_total, grand_total, time_saved_mins,
            items_json, engine_used, audit_hash
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            shop_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            customer_name,
            customer_phone,
            urgency,
            status,
            pay_status,
            subtotal,
            gst_total,
            grand_total,
            saved_mins if status == "APPROVED" else 0.0,
            items_serialized,
            engine_used,
            audit_hash,
        ),
    )
    conn.commit()
    conn.close()
    return order_id, audit_hash


def update_order_payment_status(order_id: str, new_status: str) -> None:
    init_db()
    conn = get_conn()
    conn.execute("UPDATE orders SET payment_status = ? WHERE order_id = ?", (new_status, order_id))
    conn.commit()
    conn.close()


def get_credit_ledger_df(shop_id: str) -> pd.DataFrame:
    init_db()
    conn = get_conn()
    df = pd.read_sql_query(
        """
        SELECT order_id, timestamp, customer_name, customer_phone, payment_status, grand_total, audit_hash
        FROM orders
        WHERE shop_id = ? AND status = 'APPROVED' AND payment_status IN ('UNPAID', 'CREDIT (UDHAAR)')
        ORDER BY timestamp DESC
        """,
        conn,
        params=(shop_id,),
    )
    conn.close()
    return df


def resolve_defect_complaint(
    shop_id: str,
    order_id: str,
    customer_name: str,
    item_name: str,
    defect_qty: int,
    reason: str,
    resolution: str,
    refund_amount: float,
) -> tuple[str, str]:
    init_db()
    comp_id = f"CMP-{datetime.now().strftime('%H%M%S')}"
    seal_input = f"{comp_id}|{order_id}|{item_name}|{defect_qty}|{resolution}|{refund_amount:.2f}"
    audit_hash = hashlib.sha256(seal_input.encode("utf-8")).hexdigest()[:16].upper()

    conn = get_conn()
    if resolution == "FREE REPLACEMENT":
        conn.execute(
            "UPDATE inventory SET stock_qty = MAX(0, stock_qty - ?) WHERE shop_id = ? AND item_name = ?",
            (int(defect_qty), shop_id, item_name),
        )
    elif resolution == "UPI REFUND / CREDIT NOTE" and order_id:
        conn.execute(
            "UPDATE orders SET payment_status = 'PARTIAL REFUND' WHERE order_id = ?",
            (order_id,),
        )

    conn.execute(
        """
        INSERT INTO complaints (
            complaint_id, shop_id, order_id, timestamp, customer_name,
            item_name, defect_qty, reason, resolution, refund_amount, audit_hash
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            comp_id,
            shop_id,
            order_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            customer_name,
            item_name,
            int(defect_qty),
            reason,
            resolution,
            float(refund_amount),
            audit_hash,
        ),
    )
    conn.commit()
    conn.close()
    return comp_id, audit_hash


def get_complaints_df(shop_id: str) -> pd.DataFrame:
    init_db()
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT * FROM complaints WHERE shop_id = ? ORDER BY timestamp DESC",
        conn,
        params=(shop_id,),
    )
    conn.close()
    return df


def verify_order_seal(order_id: str, provided_hash: str) -> tuple[bool, str]:
    init_db()
    conn = get_conn()
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id.strip().upper(),)).fetchone()
    conn.close()

    if not row:
        return False, f"Order ID '{order_id}' not found in audit ledger."

    expected_hash = compute_seal(
        row["order_id"],
        row["customer_name"],
        row["status"],
        float(row["grand_total"]),
        row["items_json"],
    )
    clean_input = provided_hash.strip().upper()
    if clean_input == expected_hash and clean_input == row["audit_hash"]:
        return (
            True,
            f"VERIFIED INVOICE: Order {row['order_id']} for {row['customer_name']} "
            f"(Rs. {float(row['grand_total']):,.2f} | {row['status']} | {row['payment_status']}) matches SHA-256 seal `{expected_hash}`.",
        )
    return (
        False,
        f"INTEGRITY ALERT: Seal mismatch! Expected `{expected_hash}` for Order {row['order_id']}, received `{clean_input}`.",
    )


def get_orders_df(shop_id: str) -> pd.DataFrame:
    init_db()
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT * FROM orders WHERE shop_id = ? ORDER BY timestamp DESC",
        conn,
        params=(shop_id,),
    )
    conn.close()
    return df


def generate_quotation_pdf(
    order_id: str,
    customer_name: str,
    customer_phone: str,
    line_items: list[dict],
    audit_hash: str = "",
    shop_name: str = "VyaparFlow Store",
    upi_id: str = "vyaparflow@oksbi",
    qr_png_bytes: bytes | None = None,
) -> bytes:
    subtotal, gst_total, grand_total, _ = calculate_totals(line_items)
    safe_shop = shop_name.upper().encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, f"{safe_shop}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "TAX INVOICE & UPI SETTLEMENT STATEMENT (VYAPARFLOW)", new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(
        0,
        6,
        f"Invoice ID: {order_id}   |   Date: {datetime.now().strftime('%d-%b-%Y %I:%M %p')}",
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, f"Client: {customer_name}   |   Contact: {customer_phone or 'N/A'}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_fill_color(29, 78, 216)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(75, 8, "Line Item Description", border=1, fill=True)
    pdf.cell(22, 8, "Qty", border=1, align="C", fill=True)
    pdf.cell(30, 8, "Unit Rate", border=1, align="R", fill=True)
    pdf.cell(23, 8, "GST %", border=1, align="C", fill=True)
    pdf.cell(40, 8, "Amount (Rs.)", border=1, align="R", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 10)
    for it in line_items:
        qty = int(it["approved_qty"])
        if qty <= 0:
            continue
        rate = float(it["unit_price"])
        gst_p = float(it["gst_percent"])
        row_total = qty * rate * (1 + gst_p / 100.0)
        safe_name = str(it["item_name"]).encode("latin-1", "replace").decode("latin-1")[:36]

        pdf.cell(75, 8, safe_name, border=1)
        pdf.cell(22, 8, f"{qty} {it['unit']}", border=1, align="C")
        pdf.cell(30, 8, f"{rate:,.2f}", border=1, align="R")
        pdf.cell(23, 8, f"{gst_p:.0f}%", border=1, align="C")
        pdf.cell(40, 8, f"{row_total:,.2f}", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(150, 7, "Taxable Subtotal:", align="R")
    pdf.cell(40, 7, f"Rs. {subtotal:,.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(150, 7, "Applicable GST:", align="R")
    pdf.cell(40, 7, f"Rs. {gst_total:,.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(150, 8, "NET PAYABLE AMOUNT:", align="R")
    pdf.cell(40, 8, f"Rs. {grand_total:,.2f}", align="R", new_x="LMARGIN", new_y="NEXT")

    if qr_png_bytes:
        pdf.ln(6)
        qr_y = pdf.get_y()
        pdf.image(io.BytesIO(qr_png_bytes), x=15, y=qr_y, w=34)
        pdf.set_xy(54, qr_y + 4)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 6, "SCAN TO SETTLE VIA UPI (GPay / PhonePe / Paytm)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(54)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, f"Merchant VPA: {upi_id}   |   Payable: Rs. {grand_total:,.2f}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(54)
        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(0, 6, f"SHA-256 Verification Seal: {audit_hash}", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.ln(8)
        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(
            0,
            6,
            f"Merchant VPA: {upi_id} | Verification Seal (SHA-256): {audit_hash}",
            new_x="LMARGIN",
            new_y="NEXT",
        )
    return bytes(pdf.output())


def generate_voice_summary(
    customer_name: str,
    grand_total: float,
    item_count: int,
    lang_code: str = "kn",
    shop_name: str = "",
) -> bytes | None:
    try:
        if lang_code == "kn":
            text = (
                f"ನಮಸ್ಕಾರ {customer_name}. {shop_name} ಕಡೆಯಿಂದ ನಿಮ್ಮ {item_count} ವಸ್ತುಗಳ ಆರ್ಡರ್ ದೃಢೀಕರಿಸಲಾಗಿದೆ. "
                f"ಒಟ್ಟು ಮೊತ್ತ {int(round(grand_total))} ರೂಪಾಯಿಗಳು. ಇನ್‌ವಾಯ್ಸ್‌ನಲ್ಲಿರುವ ಕ್ಯೂಆರ್ ಕೋಡ್ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಯುಪಿಐ ಮೂಲಕ ಪಾವತಿಸಬಹುದು."
            )
        else:
            text = (
                f"Order authorized by {shop_name} for {customer_name}. {item_count} line items confirmed. "
                f"Net payable amount is {int(round(grand_total))} rupees. Please scan the embedded UPI QR code on your invoice to settle."
            )
        fp = io.BytesIO()
        gTTS(text=text, lang=lang_code).write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None


def generate_credit_reminder_audio(
    customer_name: str,
    amount: float,
    order_id: str,
    shop_name: str,
    lang_code: str = "kn",
) -> bytes | None:
    try:
        if lang_code == "kn":
            text = (
                f"ನಮಸ್ಕಾರ {customer_name}. {shop_name} ಕಡೆಯಿಂದ ಸೌಹಾರ್ದಯುತ ನೆನಪು. "
                f"ನಿಮ್ಮ ಆರ್ಡರ್ ಸಂಖ್ಯೆ {order_id} ರ ಬಾಕಿ ಮೊತ್ತ {int(round(amount))} ರೂಪಾಯಿಗಳು ಬಾಕಿ ಇದೆ. "
                f"ದಯವಿಟ್ಟು ಯುಪಿಐ ಮೂಲಕ ಪಾವತಿಸಿ ಸಹಕರಿಸಿ."
            )
        else:
            text = (
                f"Greetings {customer_name}, a polite payment reminder from {shop_name}. "
                f"An amount of {int(round(amount))} rupees against invoice {order_id} is pending settlement. "
                f"Kindly settle via UPI at your earliest convenience."
            )
        fp = io.BytesIO()
        gTTS(text=text, lang=lang_code).write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None


def generate_owner_briefing_audio(
    shop_name: str,
    this_month_sales: float,
    pending_credit: float,
    low_stock_count: int,
    lang_code: str = "kn",
) -> bytes | None:
    try:
        if lang_code == "kn":
            text = (
                f"ನಮಸ್ಕಾರ, {shop_name} ಇಂದಿನ ವ್ಯಾಪಾರ ವರದಿ. "
                f"ಈ ತಿಂಗಳ ಒಟ್ಟು ಆರ್ಡರ್ ಮೊತ್ತ {int(round(this_month_sales))} ರೂಪಾಯಿಗಳು. "
                f"ಗ್ರಾಹಕರಿಂದ ಬರಬೇಕಾದ ಬಾಕಿ {int(round(pending_credit))} ರೂಪಾಯಿಗಳು. "
                f"ಮತ್ತು {low_stock_count} ವಸ್ತುಗಳ ಸ್ಟಾಕ್ ಕಡಿಮೆಯಿದ್ದು ತಕ್ಷಣ ತರಿಸಬೇಕಾಗಿದೆ."
            )
        else:
            text = (
                f"Good day! Here is the live operations briefing for {shop_name}. "
                f"This month's total authorized orders stand at {int(round(this_month_sales))} rupees. "
                f"Pending customer credit and UPI receivables total {int(round(pending_credit))} rupees, "
                f"and {low_stock_count} catalog items are below reorder threshold."
            )
        fp = io.BytesIO()
        gTTS(text=text, lang=lang_code).write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None