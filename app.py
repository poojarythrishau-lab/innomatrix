import io
import json
from datetime import datetime, timedelta
from urllib.parse import quote
from PIL import Image, ImageOps
from gtts import gTTS
import streamlit as st
import pandas as pd

try:
    import plotly.express as px
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

from llm_client import extract_order_json
from ops_engine import (
    init_db,
    get_shops_df,
    find_shop_by_contact,
    dispatch_4digit_otp,
    create_shop,
    update_shop_upi,
    get_inventory_df,
    get_low_stock_items,
    update_daily_rates,
    add_restock_items,
    import_inventory_csv,
    evaluate_order_items,
    calculate_totals,
    finalize_order,
    update_order_payment_status,
    get_credit_ledger_df,
    resolve_defect_complaint,
    get_complaints_df,
    verify_order_seal,
    get_orders_df,
    generate_upi_qr_png,
    generate_quotation_pdf,
    generate_voice_summary,
    generate_credit_reminder_audio,
    generate_owner_briefing_audio,
)

st.set_page_config(
    page_title="VyaparFlow | Enterprise MSME Operations Suite",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #F8FAFC; color: #0F172A; }
    section[data-testid="stSidebar"] {
        background-color: #EFF6FF;
        border-right: 1px solid #BFDBFE;
    }
    h1, h2, h3, h4, p, label, span, .stMarkdown { color: #0F172A !important; }
    .hero-banner {
        background: linear-gradient(90deg, #1E3A8A 0%, #1D4ED8 100%);
        padding: 16px 22px;
        border-radius: 10px;
        margin-bottom: 10px;
    }
    .hero-banner h1, .hero-banner p { color: #FFFFFF !important; margin: 0; }
    .hero-banner p { opacity: 0.92; font-size: 0.93rem; margin-top: 4px; }
    .login-hero {
        background: linear-gradient(120deg, #0F172A 0%, #1E3A8A 60%, #1D4ED8 100%);
        padding: 24px 28px;
        border-radius: 12px;
        margin-bottom: 18px;
    }
    .login-hero h1, .login-hero p { color: #FFFFFF !important; margin: 0; }
    .login-hero p { opacity: 0.9; margin-top: 6px; font-size: 0.98rem; }
    .otp-sms-box {
        background-color: #ECFDF5;
        border: 1.5px solid #10B981;
        border-radius: 8px;
        padding: 12px 14px;
        margin: 10px 0;
    }
    .sub-box {
        background-color: #EFF6FF;
        border: 1px dashed #2563EB;
        border-radius: 7px;
        padding: 8px 12px;
        margin-top: 6px;
        margin-bottom: 6px;
        font-size: 0.85rem;
    }
    .flow-step {
        background-color: #FFFFFF;
        border-left: 4px solid #1D4ED8;
        border-radius: 6px;
        padding: 9px 12px;
        margin-bottom: 8px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
    }
    .flow-step-title { font-weight: 700; font-size: 0.88rem; color: #1E3A8A !important; }
    .flow-step-desc { font-size: 0.80rem; color: #334155 !important; margin-top: 2px; }
    .badge-ok {
        background-color: #DCFCE7; color: #166534 !important;
        padding: 3px 10px; border-radius: 12px; font-weight: 700; font-size: 0.82rem;
    }
    .badge-warn {
        background-color: #FEF3C7; color: #92400E !important;
        padding: 3px 10px; border-radius: 12px; font-weight: 700; font-size: 0.82rem;
    }
    .badge-err {
        background-color: #FEE2E2; color: #991B1B !important;
        padding: 3px 10px; border-radius: 12px; font-weight: 700; font-size: 0.82rem;
    }
    .stButton > button[kind="primary"],
    .stDownloadButton > button[kind="primary"] {
        background-color: #1D4ED8 !important;
        border: 1px solid #1E40AF !important;
        border-radius: 7px;
        font-weight: 600;
    }
    .stButton > button[kind="primary"] p,
    .stDownloadButton > button[kind="primary"] p {
        color: #FFFFFF !important;
    }
    .stButton > button[kind="secondary"],
    .stDownloadButton > button[kind="secondary"],
    .stLinkButton > a {
        background-color: #FFFFFF !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 7px;
        font-weight: 600;
    }
    .stButton > button[kind="secondary"] p,
    .stDownloadButton > button[kind="secondary"] p,
    .stLinkButton > a p {
        color: #0F172A !important;
    }
    .total-card {
        background-color: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 8px;
    }
    .total-label { font-size: 0.82rem; color: #475569 !important; font-weight: 600; }
    .total-val { font-size: 1.25rem; color: #0F172A !important; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()


@st.cache_data(show_spinner=False)
def get_workflow_guide_audio(lang_code: str = "kn") -> bytes | None:
    try:
        if lang_code == "kn":
            script = (
                "ವ್ಯಾಪಾರ್ ಫ್ಲೋಗೆ ಸ್ವಾಗತ. "
                "ಹಂತ ಒಂದು: ನಿಮ್ಮ ಹತ್ತು ಅಂಕಿಯ ಮೊಬೈಲ್ ನಂಬರ್ ಹಾಕಿ ನಾಲ್ಕು ಅಂಕಿಯ ಓಟಿಪಿ ಪಡೆದು ಲಾಗಿನ್ ಆಗಿ. "
                "ಹಂತ ಎರಡು: ಗ್ರಾಹಕರ ಆರ್ಡರ್ ಚೀಟಿ ಅಥವಾ ವಾಯ್ಸ್ ನೋಟ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಪರಿಶೀಲಿಸಿ ಅಪ್ರೂವ್ ಒತ್ತಿರಿ. "
                "ಹಂತ ಮೂರು: ಯುಪಿಐ ಕ್ಯೂಆರ್ ಅಥವಾ ಉದ್ರಿ ಖಾತಾ ದಾಖಲಿಸಿ ವಾಟ್ಸಾಪ್ ನೆನಪು ಕಳುಹಿಸಿ."
            )
        else:
            script = (
                "Welcome to VyaparFlow. "
                "Step 1: Authenticate using your 10-digit mobile number via a 4-digit OTP. "
                "Step 2: Capture walk-in slips or voice notes, swap out-of-stock items in one click, and authorize the invoice. "
                "Step 3: Settle via UPI QR or record on Credit Khata with automated WhatsApp and voice reminders."
            )
        buf = io.BytesIO()
        gTTS(text=script, lang=lang_code).write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception:
        return None


if "logged_in_shop_id" not in st.session_state:
    st.session_state["logged_in_shop_id"] = None
if "login_otp_state" not in st.session_state:
    st.session_state["login_otp_state"] = None
if "reg_otp_state" not in st.session_state:
    st.session_state["reg_otp_state"] = None
if "order_version" not in st.session_state:
    st.session_state["order_version"] = 0
if "intake_version" not in st.session_state:
    st.session_state["intake_version"] = 0
if "restock_version" not in st.session_state:
    st.session_state["restock_version"] = 0
if "current_order" not in st.session_state:
    st.session_state["current_order"] = None
if "evaluated_items" not in st.session_state:
    st.session_state["evaluated_items"] = []
if "approved_receipt" not in st.session_state:
    st.session_state["approved_receipt"] = None
if "sample_text" not in st.session_state:
    st.session_state["sample_text"] = ""
if "scanned_restock_items" not in st.session_state:
    st.session_state["scanned_restock_items"] = []
if "briefing_audio" not in st.session_state:
    st.session_state["briefing_audio"] = None


def reset_workspace(clear_receipt: bool = True) -> None:
    st.session_state["intake_version"] += 1
    st.session_state["order_version"] += 1
    st.session_state["current_order"] = None
    st.session_state["evaluated_items"] = []
    st.session_state["sample_text"] = ""
    if clear_receipt:
        st.session_state["approved_receipt"] = None


# ==============================================================================
# SIDEBAR: STANDARD OPERATING WORKFLOW & BILINGUAL VOICE ASSISTANCE
# ==============================================================================
with st.sidebar:
    st.markdown("### Standard Operating Workflow")
    st.caption("Guided operational protocol for merchant teams (ಸಹಾಯ).")

    st.markdown(
        """
        <div class="flow-step">
            <div class="flow-step-title">Phase 1: Mobile OTP Access</div>
            <div class="flow-step-desc">Sign in via your 10-digit mobile number using a 4-digit one-time verification code.</div>
        </div>
        <div class="flow-step">
            <div class="flow-step-title">Phase 2: Smart Order &amp; Auto-Swap</div>
            <div class="flow-step-desc">Capture counter slips or voice notes; swap out-of-stock SKUs with in-stock alternatives in one click.</div>
        </div>
        <div class="flow-step">
            <div class="flow-step-title">Phase 3: UPI QR &amp; Credit Khata</div>
            <div class="flow-step-desc">Settle immediately via UPI QR or log as Credit (Udhaar) with 1-tap Kannada voice reminders.</div>
        </div>
        <div class="flow-step">
            <div class="flow-step-title">Phase 4: Supplier Scan &amp; Claims</div>
            <div class="flow-step-desc">Scan wholesaler bills in Tab 2 to auto-add stock, and manage post-delivery claims in Tab 4.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Voice Walkthrough (ಕನ್ನಡ / English)")
    kn_guide = get_workflow_guide_audio("kn")
    if kn_guide:
        st.caption("ಕನ್ನಡ ಮಾರ್ಗದರ್ಶಿ (Kannada Audio Guide):")
        st.audio(kn_guide, format="audio/mp3")

    en_guide = get_workflow_guide_audio("en")
    if en_guide:
        st.caption("English Audio Guide:")
        st.audio(en_guide, format="audio/mp3")


# ==============================================================================
# SCREEN 1: PASSWORDLESS MOBILE NUMBER 4-DIGIT OTP LOGIN & ONBOARDING
# ==============================================================================
shops_df = get_shops_df()
shop_ids = shops_df["shop_id"].tolist()

if st.session_state["logged_in_shop_id"] not in shop_ids:
    st.markdown(
        """
        <div class="login-hero">
            <h1>VyaparFlow &mdash; Multi-Tenant Merchant Authentication Portal</h1>
            <p>Passwordless 10-Digit Mobile OTP Verification &bull; Automated Storefront Identification &bull; Role-Isolated Ledger</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    login_col, reg_col = st.columns([1.1, 1.1], gap="large")

    with login_col:
        with st.container(border=True):
            st.subheader("1. Existing Merchant Sign-In")
            st.caption("Enter your registered 10-digit mobile number to receive a 4-digit authentication OTP.")

            st.markdown(
                "**Registered Merchant Mobile Numbers (Demo):**  \n"
                "• Hardware & Electrical: `9845011111`  \n"
                "• Floriculture & Garlands: `9845022222`  \n"
                "• Bakery & Confectionery: `9845033333`"
            )

            login_contact = st.text_input(
                "Registered 10-Digit Mobile Number",
                placeholder="e.g., 9845011111",
                key="login_contact_box",
            )

            if st.button("Request Verification OTP", type="primary", use_container_width=True):
                matched_shop = find_shop_by_contact(login_contact)
                if not matched_shop:
                    st.error("Mobile number not recognized. Please complete New Storefront Onboarding on the right or use a registered demo number.")
                    st.session_state["login_otp_state"] = None
                else:
                    otp_code, status_msg, is_real_sent = dispatch_4digit_otp(login_contact, matched_shop["shop_name"])
                    st.session_state["login_otp_state"] = {
                        "shop_id": matched_shop["shop_id"],
                        "shop_name": matched_shop["shop_name"],
                        "shop_type": matched_shop["shop_type"],
                        "city": matched_shop["city"],
                        "contact": login_contact.strip(),
                        "otp": otp_code,
                        "status_msg": status_msg,
                        "is_real_sent": is_real_sent,
                    }
                    st.rerun()

            l_state = st.session_state["login_otp_state"]
            if l_state:
                if l_state["is_real_sent"]:
                    st.markdown(
                        f"""
                        <div class="otp-sms-box">
                            <b>Storefront Identified:</b> {l_state['shop_name']} ({l_state['shop_type']} &mdash; {l_state['city']})<br/>
                            <b>{l_state['status_msg']}</b>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="otp-sms-box">
                            <b>Storefront Identified:</b> {l_state['shop_name']} ({l_state['shop_type']} &mdash; {l_state['city']})<br/>
                            <b>{l_state['status_msg']}:</b> Verification Code: <span style="font-size:1.25rem; font-weight:800; color:#047857;">{l_state['otp']}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if "@" not in l_state["contact"]:
                        digits_l = "".join(ch for ch in l_state["contact"] if ch.isdigit())
                        wa_otp_text = f"VyaparFlow Login OTP for {l_state['shop_name']}: {l_state['otp']}"
                        wa_otp_link = (
                            f"https://wa.me/91{digits_l[-10:]}?text={quote(wa_otp_text)}"
                            if len(digits_l) >= 10
                            else f"https://wa.me/?text={quote(wa_otp_text)}"
                        )
                        st.link_button("Receive OTP on WhatsApp", url=wa_otp_link, use_container_width=True)

                entered_login_otp = st.text_input(
                    "Enter 4-Digit Verification OTP",
                    max_chars=4,
                    placeholder="••••",
                    key="login_otp_input",
                )
                if st.button("Verify & Access Dashboard", type="primary", use_container_width=True):
                    if entered_login_otp.strip() == l_state["otp"]:
                        st.session_state["logged_in_shop_id"] = l_state["shop_id"]
                        st.session_state["login_otp_state"] = None
                        st.session_state["briefing_audio"] = None
                        reset_workspace(clear_receipt=True)
                        st.rerun()
                    else:
                        st.error("Verification failed. Please enter the exact 4-digit OTP.")

    with reg_col:
        with st.container(border=True):
            st.subheader("2. New Storefront Onboarding")
            st.caption("Register your business with your 10-digit mobile number to receive a 4-digit activation OTP.")

            new_sname = st.text_input("Registered Business Name", placeholder="e.g., Moodbidri Medical & Surgical")
            c_cat, c_area = st.columns(2)
            new_stype = c_cat.text_input("Industry Sector", placeholder="e.g., Pharmacy / Retail")
            new_scity = c_area.text_input("Operating Location", value="Moodbidri")

            c_ph, c_em = st.columns(2)
            new_sphone = c_ph.text_input("Authorized Mobile Number (for SMS OTP)", placeholder="e.g., 9845044444")
            new_semail = c_em.text_input("Official Email (Optional)", placeholder="e.g., accounts@business.in")
            new_supi = st.text_input("Merchant VPA / UPI ID", placeholder="e.g., moodbidrimed@oksbi")

            if st.button("Register & Dispatch Activation OTP", use_container_width=True):
                otp_target = new_sphone.strip() or new_semail.strip()
                if not new_sname.strip() or not new_stype.strip() or not otp_target:
                    st.warning("Please provide Business Name, Industry Sector, and Authorized Mobile Number.")
                elif (new_sphone.strip() and find_shop_by_contact(new_sphone)) or (
                    new_semail.strip() and find_shop_by_contact(new_semail)
                ):
                    st.warning("This mobile number is already registered with an existing storefront. Please sign in on the left.")
                else:
                    otp_code, status_msg, is_real_sent = dispatch_4digit_otp(otp_target, new_sname.strip())
                    st.session_state["reg_otp_state"] = {
                        "shop_name": new_sname.strip(),
                        "shop_type": new_stype.strip(),
                        "city": new_scity.strip() or "Karnataka",
                        "phone": new_sphone.strip(),
                        "email": new_semail.strip(),
                        "upi_id": new_supi.strip(),
                        "contact": otp_target,
                        "otp": otp_code,
                        "status_msg": status_msg,
                        "is_real_sent": is_real_sent,
                    }
                    st.rerun()

            r_state = st.session_state["reg_otp_state"]
            if r_state:
                if r_state["is_real_sent"]:
                    st.markdown(
                        f"""
                        <div class="otp-sms-box">
                            <b>{r_state['status_msg']}</b>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="otp-sms-box">
                            <b>{r_state['status_msg']}:</b><br/>
                            4-Digit Activation OTP for <b>{r_state['shop_name']}</b>: <span style="font-size:1.25rem; font-weight:800; color:#047857;">{r_state['otp']}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if "@" not in r_state["contact"]:
                        digits_r = "".join(ch for ch in r_state["contact"] if ch.isdigit())
                        wa_reg_text = f"VyaparFlow Activation OTP for {r_state['shop_name']}: {r_state['otp']}"
                        wa_reg_link = (
                            f"https://wa.me/91{digits_r[-10:]}?text={quote(wa_reg_text)}"
                            if len(digits_r) >= 10
                            else f"https://wa.me/?text={quote(wa_reg_text)}"
                        )
                        st.link_button("Receive OTP on WhatsApp", url=wa_reg_link, use_container_width=True)

                entered_reg_otp = st.text_input(
                    "Enter 4-Digit Activation OTP",
                    max_chars=4,
                    placeholder="••••",
                    key="reg_otp_input",
                )
                if st.button("Verify & Activate Storefront", type="primary", use_container_width=True):
                    if entered_reg_otp.strip() == r_state["otp"]:
                        created_id = create_shop(
                            r_state["shop_name"],
                            r_state["shop_type"],
                            r_state["city"],
                            r_state["phone"],
                            r_state["email"],
                            r_state["upi_id"],
                        )
                        st.session_state["logged_in_shop_id"] = created_id
                        st.session_state["reg_otp_state"] = None
                        st.session_state["briefing_audio"] = None
                        reset_workspace(clear_receipt=True)
                        st.rerun()
                    else:
                        st.error("Invalid activation code. Please enter the 4-digit OTP.")

    st.stop()


# ==============================================================================
# AUTHENTICATED STOREFRONT HEADER BAR + LIVE OWNER AUDIO BRIEFING
# ==============================================================================
selected_shop_id = st.session_state["logged_in_shop_id"]
active_shop_row = shops_df[shops_df["shop_id"] == selected_shop_id].iloc[0]
active_shop_name = str(active_shop_row["shop_name"])
active_shop_type = str(active_shop_row["shop_type"])
active_shop_city = str(active_shop_row["city"])
active_shop_phone = str(active_shop_row["owner_phone"] or active_shop_row["owner_email"] or "N/A")
active_shop_upi = str(active_shop_row["upi_id"])

top_bar1, top_bar2 = st.columns([4.5, 1])
with top_bar1:
    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>VyaparFlow &mdash; {active_shop_name}</h1>
            <p>Sector: <b>{active_shop_type}</b> ({active_shop_city}) &bull; Merchant Mobile: <b>{active_shop_phone}</b> &bull; Settlement VPA: <b>{active_shop_upi}</b></p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top_bar2:
    st.write("")
    if st.button("Switch Storefront / Sign Out", use_container_width=True):
        st.session_state["logged_in_shop_id"] = None
        st.session_state["login_otp_state"] = None
        st.session_state["reg_otp_state"] = None
        st.session_state["briefing_audio"] = None
        st.session_state["scanned_restock_items"] = []
        reset_workspace(clear_receipt=True)
        st.rerun()

with st.container(border=True):
    b_col1, b_col2, b_col3 = st.columns([2.3, 1, 1])
    b_col1.markdown(
        "**Live Owner Audio Briefing:** Listen to a 15-second real-time voice summary of this month's sales, pending credit receivables, and low-stock alerts."
    )
    if b_col2.button("Play Kannada Briefing (ಕನ್ನಡ)", use_container_width=True):
        orders_now = get_orders_df(selected_shop_id)
        this_ym = datetime.now().strftime("%Y-%m")
        app_this_m = orders_now[(orders_now["status"] == "APPROVED") & (orders_now["timestamp"].str.startswith(this_ym))]
        sales_val = float(app_this_m["grand_total"].sum()) if not app_this_m.empty else 0.0
        cred_df = get_credit_ledger_df(selected_shop_id)
        cred_val = float(cred_df["grand_total"].sum()) if not cred_df.empty else 0.0
        low_cnt = len(get_low_stock_items(selected_shop_id, threshold=5))
        st.session_state["briefing_audio"] = generate_owner_briefing_audio(
            active_shop_name, sales_val, cred_val, low_cnt, lang_code="kn"
        )
    if b_col3.button("Play English Briefing", use_container_width=True):
        orders_now = get_orders_df(selected_shop_id)
        this_ym = datetime.now().strftime("%Y-%m")
        app_this_m = orders_now[(orders_now["status"] == "APPROVED") & (orders_now["timestamp"].str.startswith(this_ym))]
        sales_val = float(app_this_m["grand_total"].sum()) if not app_this_m.empty else 0.0
        cred_df = get_credit_ledger_df(selected_shop_id)
        cred_val = float(cred_df["grand_total"].sum()) if not cred_df.empty else 0.0
        low_cnt = len(get_low_stock_items(selected_shop_id, threshold=5))
        st.session_state["briefing_audio"] = generate_owner_briefing_audio(
            active_shop_name, sales_val, cred_val, low_cnt, lang_code="en"
        )
    if st.session_state["briefing_audio"]:
        st.audio(st.session_state["briefing_audio"], format="audio/mp3")

tab_ops, tab_inv, tab_audit, tab_defects = st.tabs(
    [
        "1. Order Intake & Invoice Authorization",
        "2. Daily Rate Management & Supplier Restock",
        "3. Monthly Statistics, Credit Ledger & Seal Check",
        "4. Post-Delivery Claims & Returns",
    ]
)


def _prepare_rotated_image(raw_bytes: bytes, rotation_choice: str) -> bytes:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_bytes)))
    if rotation_choice == "90° Clockwise":
        img = img.rotate(-90, expand=True)
    elif rotation_choice == "270° (90° Anti-Clockwise)":
        img = img.rotate(90, expand=True)
    elif rotation_choice == "180°":
        img = img.rotate(180, expand=True)
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=92)
    return out.getvalue()


# ==============================================================================
# TAB 1: ORDER INTAKE, SMART SUBSTITUTE SWAP & INVOICE AUTHORIZATION
# ==============================================================================
with tab_ops:
    inv_df = get_inventory_df(selected_shop_id)
    catalog_names = inv_df["item_name"].tolist()
    inv_lookup = {row["item_name"]: row for _, row in inv_df.iterrows()}
    iver = st.session_state["intake_version"]

    col_in, col_out = st.columns([1, 1.35], gap="large")

    with col_in:
        st.subheader("Step 1: Order Capture")
        st.caption("Automated extraction from counter camera slips, customer voice notes, or text messages.")

        top_b1, top_b2 = st.columns([1.6, 1])
        is_flower_shop = "flower" in active_shop_type.lower() or selected_shop_id == "SHP-FL"
        is_bakery_shop = "bakery" in active_shop_type.lower() or selected_shop_id == "SHP-BK"

        if is_flower_shop:
            demo_btn_label = "Load Sample Flower Order"
        elif is_bakery_shop:
            demo_btn_label = "Load Sample Bakery Order"
        else:
            demo_btn_label = "Load Sample Hardware Order"

        if top_b1.button(demo_btn_label, use_container_width=True):
            st.session_state["intake_version"] += 1
            if is_flower_shop:
                st.session_state["sample_text"] = (
                    "Namaskara, urgent wedding order: 5 atte Mangalore Mallige, "
                    "6 kg Red Rose Petals Fresh, and 2 bunch Sacred Lotus Bunch "
                    "for Kavitha Shenoy 9845098765"
                )
            elif is_bakery_shop:
                st.session_state["sample_text"] = (
                    "Urgent event order for Rakesh Pai 9845011223: 1 Black Forest Cake 1kg, "
                    "6 Fresh Pineapple Pastry, 10 Hot Egg Puff, and 5 Veg Puff"
                )
            else:
                st.session_state["sample_text"] = (
                    "Urgent dispatch required: 3 coil Finolex 1.5 sq mm Copper Wire 90m, "
                    "5 piece 20W LED Tube Light Batten 4ft, and 2 piece Havells 32A DP MCB "
                    "for Rajesh Traders 9845012345"
                )
            st.rerun()

        if top_b2.button("Reset Workspace", use_container_width=True):
            reset_workspace(clear_receipt=True)
            st.rerun()

        slip_mode = st.radio(
            "1. Physical Order Slip (Counter Camera or File Upload):",
            ["Upload Slip Image", "Capture via Counter Camera"],
            horizontal=True,
            key=f"slip_mode_{iver}",
        )

        raw_slip_bytes = None
        if slip_mode == "Capture via Counter Camera":
            cam_img = st.camera_input(
                "Position the customer order slip within frame and capture image",
                key=f"cam_up_{iver}",
            )
            if cam_img is not None:
                raw_slip_bytes = cam_img.getvalue()
        else:
            uploaded_img = st.file_uploader(
                "Upload Order Slip Image (JPG / PNG)",
                type=["jpg", "jpeg", "png"],
                key=f"img_up_{iver}",
            )
            if uploaded_img is not None:
                raw_slip_bytes = uploaded_img.getvalue()

        active_image_bytes = None
        if raw_slip_bytes is not None:
            rot_choice = st.radio(
                "Image Orientation Adjustment:",
                ["0° (Original)", "90° Clockwise", "270° (90° Anti-Clockwise)", "180°"],
                horizontal=True,
                key=f"rot_{iver}",
            )
            active_image_bytes = _prepare_rotated_image(raw_slip_bytes, rot_choice)
            st.image(active_image_bytes, caption="Processed Order Slip", use_container_width=True)

        uploaded_audio = st.file_uploader(
            "2. Customer Voice Recording (OGG / OPUS / MP3 / WAV / M4A / MP4)",
            type=["ogg", "opus", "mp3", "wav", "m4a", "mp4"],
            key=f"aud_up_{iver}",
        )
        active_audio_bytes = None
        active_audio_mime = "audio/ogg"
        if uploaded_audio is not None:
            active_audio_bytes = uploaded_audio.getvalue()
            raw_mime = uploaded_audio.type or ""
            active_audio_mime = raw_mime if raw_mime.startswith(("audio/", "video/")) else "audio/ogg"
            st.audio(active_audio_bytes)

        raw_msg = st.text_area(
            "3. Customer Text Message (Optional if image or audio is provided):",
            value=st.session_state["sample_text"],
            height=100,
            placeholder="Enter or paste customer inquiry in English or Kannada-English...",
            key=f"msg_box_{iver}",
        )

        if st.button("Extract Line Items & Verify Stock", type="primary", use_container_width=True):
            if not raw_msg.strip() and active_image_bytes is None and active_audio_bytes is None:
                st.warning("Please provide an order slip image, voice recording, or text message before proceeding.")
            else:
                with st.spinner("Extracting order entities and validating live inventory..."):
                    extracted, engine_used = extract_order_json(
                        catalog_names=catalog_names,
                        raw_text=raw_msg,
                        image_bytes=active_image_bytes,
                        audio_bytes=active_audio_bytes,
                        audio_mime=active_audio_mime,
                    )

                if "error" in extracted and not extracted.get("items"):
                    st.error(extracted["error"])
                else:
                    eval_items = evaluate_order_items(selected_shop_id, extracted.get("items", []))
                    st.session_state["order_version"] += 1
                    st.session_state["current_order"] = {
                        "customer_name": extracted.get("customer_name") or "Walk-in Customer",
                        "customer_phone": extracted.get("customer_phone") or "",
                        "urgency": extracted.get("urgency") or "Normal",
                        "engine_used": engine_used,
                    }
                    st.session_state["evaluated_items"] = eval_items
                    st.session_state["approved_receipt"] = None
                    st.rerun()

    with col_out:
        st.subheader("Step 2: Discrepancy Resolution & Authorization")

        order_meta = st.session_state["current_order"]
        eval_items = st.session_state["evaluated_items"]
        receipt = st.session_state["approved_receipt"]

        if not order_meta and not receipt:
            st.info("Submit an order on the left to verify stock availability, swap any out-of-stock SKUs, and generate an invoice.")
        elif order_meta:
            ver = st.session_state["order_version"]
            st.caption(f"Extraction Engine: **{order_meta['engine_used']}** | Priority: **{order_meta['urgency']}**")

            c1, c2 = st.columns(2)
            cust_name = c1.text_input("Client / Entity Name", value=order_meta["customer_name"], key=f"cname_{ver}")
            cust_phone = c2.text_input("Client Contact Number", value=order_meta["customer_phone"], key=f"cphone_{ver}")

            st.markdown("#### Line-Item Inventory Validation & Smart Substitution")
            edited_items = []
            dropdown_options = ["[Exclude Item]"] + catalog_names

            for idx, item in enumerate(eval_items):
                with st.container(border=True):
                    top_l, top_r = st.columns([2.2, 1])
                    status_tag = item["status"]
                    if status_tag == "OK":
                        badge_html = '<span class="badge-ok">IN STOCK</span>'
                    elif status_tag == "LOW STOCK":
                        badge_html = '<span class="badge-warn">LOW STOCK &mdash; ADJUSTED</span>'
                    else:
                        badge_html = f'<span class="badge-err">{status_tag}</span>'

                    top_l.markdown(f"**Extracted Request:** `{item['raw_text']}` &nbsp; {badge_html}", unsafe_allow_html=True)
                    top_r.caption(f"Status: {item['issue']}")

                    sub_info = item.get("suggested_substitute")
                    if sub_info and status_tag in ("OUT OF STOCK", "LOW STOCK"):
                        sub_c1, sub_c2 = st.columns([2.3, 1])
                        sub_c1.markdown(
                            f'<div class="sub-box"><b>Smart In-Stock Substitute:</b> {sub_info["item_name"]} '
                            f'({sub_info["stock_qty"]} {sub_info["unit"]} available @ Rs. {sub_info["unit_price"]:,.0f})</div>',
                            unsafe_allow_html=True,
                        )
                        if sub_c2.button(
                            "1-Click Swap SKU",
                            key=f"swap_{ver}_{idx}",
                            use_container_width=True,
                        ):
                            swapped_qty = min(int(item["requested_qty"]), int(sub_info["stock_qty"]))
                            st.session_state["evaluated_items"][idx] = {
                                "raw_text": item["raw_text"],
                                "item_name": sub_info["item_name"],
                                "unit": sub_info["unit"],
                                "requested_qty": item["requested_qty"],
                                "approved_qty": swapped_qty,
                                "available_stock": sub_info["stock_qty"],
                                "unit_price": sub_info["unit_price"],
                                "gst_percent": sub_info["gst_percent"],
                                "status": "OK",
                                "issue": f"Substituted for {item['item_name']}",
                                "suggested_substitute": None,
                            }
                            st.session_state["order_version"] += 1
                            st.rerun()

                    ed1, ed2, ed3 = st.columns([2.2, 1, 1.2])
                    default_idx = (
                        dropdown_options.index(item["item_name"])
                        if item["item_name"] in dropdown_options
                        else 0
                    )
                    chosen_name = ed1.selectbox(
                        "Catalog SKU Match",
                        options=dropdown_options,
                        index=default_idx,
                        key=f"sel_{ver}_{idx}",
                    )

                    if chosen_name == "[Exclude Item]":
                        ed2.metric("Allocation", "Excluded")
                        ed3.metric("Line Total", "Rs. 0")
                        continue

                    cat_row = inv_lookup[chosen_name]
                    avail_stock = int(cat_row["stock_qty"])
                    unit_price = float(cat_row["unit_price"])
                    gst_pct = float(cat_row["gst_percent"])
                    unit_label = str(cat_row["unit"])

                    safe_default_qty = min(int(item["approved_qty"]), avail_stock) if avail_stock > 0 else 0
                    approved_qty = ed2.number_input(
                        f"Authorized Qty ({unit_label} | Avail: {avail_stock})",
                        min_value=0,
                        max_value=max(0, avail_stock),
                        value=safe_default_qty,
                        step=1,
                        key=f"qty_{ver}_{idx}",
                    )

                    line_total = approved_qty * unit_price * (1 + gst_pct / 100.0)
                    ed3.metric(f"Rs.{unit_price:,.0f}/{unit_label} ({gst_pct:.0f}% GST)", f"Rs. {line_total:,.2f}")

                    edited_items.append(
                        {
                            "raw_text": item["raw_text"],
                            "item_name": chosen_name,
                            "unit": unit_label,
                            "requested_qty": item["requested_qty"],
                            "approved_qty": approved_qty,
                            "available_stock": avail_stock,
                            "unit_price": unit_price,
                            "gst_percent": gst_pct,
                            "status": "READY" if approved_qty > 0 else "ZERO QTY",
                            "issue": item["issue"],
                        }
                    )

            subtotal, gst_total, grand_total, saved_mins = calculate_totals(edited_items)

            t1, t2 = st.columns(2)
            t1.markdown(
                f'<div class="total-card"><div class="total-label">Taxable Subtotal</div><div class="total-val">Rs. {subtotal:,.2f}</div></div>',
                unsafe_allow_html=True,
            )
            t2.markdown(
                f'<div class="total-card"><div class="total-label">Applicable GST</div><div class="total-val">Rs. {gst_total:,.2f}</div></div>',
                unsafe_allow_html=True,
            )
            t3, t4 = st.columns(2)
            t3.markdown(
                f'<div class="total-card"><div class="total-label">Net Payable Amount</div><div class="total-val">Rs. {grand_total:,.2f}</div></div>',
                unsafe_allow_html=True,
            )
            t4.markdown(
                f'<div class="total-card"><div class="total-label">Processing Time Saved</div><div class="total-val">{saved_mins} mins</div></div>',
                unsafe_allow_html=True,
            )

            st.markdown("---")
            btn_approve, btn_reject = st.columns(2)

            if btn_approve.button("Approve Order & Generate Invoice", type="primary", use_container_width=True):
                valid_lines = [x for x in edited_items if x["approved_qty"] > 0]
                if not valid_lines:
                    st.error("At least one line item must have an Authorized Quantity greater than 0.")
                else:
                    order_id, audit_hash = finalize_order(
                        shop_id=selected_shop_id,
                        customer_name=cust_name,
                        customer_phone=cust_phone,
                        urgency=order_meta["urgency"],
                        status="APPROVED",
                        line_items=valid_lines,
                        engine_used=order_meta["engine_used"],
                    )
                    qr_bytes, upi_uri = generate_upi_qr_png(
                        active_shop_upi, active_shop_name, grand_total, order_id
                    )
                    pdf_bytes = generate_quotation_pdf(
                        order_id,
                        cust_name,
                        cust_phone,
                        valid_lines,
                        audit_hash,
                        shop_name=active_shop_name,
                        upi_id=active_shop_upi,
                        qr_png_bytes=qr_bytes,
                    )
                    kn_audio = generate_voice_summary(
                        cust_name, grand_total, len(valid_lines), lang_code="kn", shop_name=active_shop_name
                    )
                    en_audio = generate_voice_summary(
                        cust_name, grand_total, len(valid_lines), lang_code="en", shop_name=active_shop_name
                    )
                    kn_reminder = generate_credit_reminder_audio(
                        cust_name, grand_total, order_id, active_shop_name, lang_code="kn"
                    )

                    items_summary = ", ".join([f"{x['approved_qty']} {x['unit']} {x['item_name']}" for x in valid_lines])
                    wa_reply = (
                        f"Greetings {cust_name}, your order ({order_id}) with {active_shop_name} is confirmed.\n"
                        f"Items: {items_summary}\n"
                        f"Total Payable: Rs. {grand_total:,.2f}\n"
                        f"UPI Settlement VPA: {active_shop_upi} (or scan the QR code on the attached invoice)\n"
                        f"Verification Seal: {audit_hash}"
                    )

                    digits = "".join(ch for ch in cust_phone if ch.isdigit())
                    if len(digits) == 10:
                        wa_url = f"https://wa.me/91{digits}?text={quote(wa_reply)}"
                    elif len(digits) > 10:
                        wa_url = f"https://wa.me/{digits}?text={quote(wa_reply)}"
                    else:
                        wa_url = f"https://wa.me/?text={quote(wa_reply)}"

                    reset_workspace(clear_receipt=False)
                    st.session_state["approved_receipt"] = {
                        "order_id": order_id,
                        "audit_hash": audit_hash,
                        "customer_name": cust_name,
                        "customer_phone": cust_phone,
                        "grand_total": grand_total,
                        "saved_mins": saved_mins,
                        "qr_bytes": qr_bytes,
                        "upi_uri": upi_uri,
                        "pay_state": "UNPAID",
                        "pdf_bytes": pdf_bytes,
                        "kn_audio": kn_audio,
                        "en_audio": en_audio,
                        "kn_reminder": kn_reminder,
                        "wa_reply": wa_reply,
                        "wa_url": wa_url,
                    }
                    st.rerun()

            if btn_reject.button("Reject / Place on Hold", use_container_width=True):
                order_id, audit_hash = finalize_order(
                    shop_id=selected_shop_id,
                    customer_name=cust_name,
                    customer_phone=cust_phone,
                    urgency=order_meta["urgency"],
                    status="REJECTED",
                    line_items=edited_items,
                    engine_used=order_meta["engine_used"],
                )
                reset_workspace(clear_receipt=True)
                st.warning(f"Order {order_id} recorded as REJECTED (Audit Seal: {audit_hash}). Inventory unchanged.")
                st.rerun()

        if receipt and not order_meta:
            st.success(
                f"Invoice **{receipt['order_id']}** Authorized for **{receipt['customer_name']}** "
                f"(Rs. {receipt['grand_total']:,.2f}) | Verification Seal: `{receipt['audit_hash']}`"
            )

            qr_col, act_col = st.columns([1, 1.45], gap="medium")
            with qr_col:
                with st.container(border=True):
                    st.markdown("**Merchant UPI Payment QR**")
                    st.image(receipt["qr_bytes"], use_container_width=True)
                    st.caption(f"VPA: `{active_shop_upi}` | **Rs. {receipt['grand_total']:,.2f}**")
                    p_state = receipt.get("pay_state", "UNPAID")
                    if p_state == "PAID (UPI)":
                        st.success("SETTLED VIA UPI")
                    else:
                        if p_state == "CREDIT (UDHAAR)":
                            st.warning("RECORDED ON CREDIT (UDHAAR)")
                        if st.button("Confirm UPI Settlement", type="primary", use_container_width=True):
                            update_order_payment_status(receipt["order_id"], "PAID (UPI)")
                            st.session_state["approved_receipt"]["pay_state"] = "PAID (UPI)"
                            st.rerun()
                        if p_state != "CREDIT (UDHAAR)":
                            if st.button("Record as Credit (Udhaar)", use_container_width=True):
                                update_order_payment_status(receipt["order_id"], "CREDIT (UDHAAR)")
                                st.session_state["approved_receipt"]["pay_state"] = "CREDIT (UDHAAR)"
                                st.rerun()

            with act_col:
                st.download_button(
                    label="Download Tax Invoice PDF (with UPI QR & Seal)",
                    data=receipt["pdf_bytes"],
                    file_name=f"{receipt['order_id']}_Invoice.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )
                st.link_button(
                    label="Dispatch Confirmation via WhatsApp",
                    url=receipt["wa_url"],
                    use_container_width=True,
                )
                if receipt.get("pay_state") == "CREDIT (UDHAAR)":
                    rem_msg = (
                        f"Greetings {receipt['customer_name']}, polite payment reminder from {active_shop_name}. "
                        f"Invoice {receipt['order_id']} for Rs. {receipt['grand_total']:,.2f} is recorded in your Credit Khata. "
                        f"Settle anytime via UPI: {active_shop_upi}."
                    )
                    st.link_button(
                        label="Send Credit (Udhaar) Reminder on WhatsApp",
                        url=f"https://wa.me/?text={quote(rem_msg)}",
                        use_container_width=True,
                    )
                    if receipt.get("kn_reminder"):
                        st.caption("Kannada Credit (Udhaar) Voice Reminder:")
                        st.audio(receipt["kn_reminder"], format="audio/mp3")

                if receipt["kn_audio"]:
                    st.caption("Kannada Order Confirmation:")
                    st.audio(receipt["kn_audio"], format="audio/mp3")
                if receipt["en_audio"]:
                    st.caption("English Order Confirmation:")
                    st.audio(receipt["en_audio"], format="audio/mp3")

            st.text_area("Client Dispatch Summary:", value=receipt["wa_reply"], height=95)

            low_now = get_low_stock_items(selected_shop_id, threshold=5)
            if low_now:
                low_names = ", ".join([f"{x['item_name']} ({x['stock_qty']} {x['unit']} remaining)" for x in low_now])
                st.warning(f"**Automated Procurement Alert:** {low_names}")

            if st.button("Process Next Order", type="primary", use_container_width=True):
                reset_workspace(clear_receipt=True)
                st.rerun()


# ==============================================================================
# TAB 2: DAILY RATE MANAGEMENT, SUPPLIER BILL SCANNER & LIVE INVENTORY
# ==============================================================================
with tab_inv:
    st.subheader(f"Daily Rate Management & Live Inventory — {active_shop_name}")
    inv_df = get_inventory_df(selected_shop_id)
    catalog_names_t2 = inv_df["item_name"].tolist()
    rver = st.session_state["restock_version"]

    with st.expander("Scan Wholesaler Purchase Bill (Auto-Restock Live Inventory)", expanded=False):
        st.caption("Snap a photo of an incoming supplier delivery challan or paste supplier items to add stock automatically.")
        sc_col1, sc_col2 = st.columns([1.2, 1], gap="medium")
        with sc_col1:
            sup_mode = st.radio(
                "Supplier Bill Input Source:",
                ["Upload Supplier Bill Photo", "Capture via Counter Camera", "Paste Supplier Challan Text"],
                horizontal=True,
                key=f"sup_mode_{rver}",
            )
            sup_img_bytes = None
            sup_text = ""
            if sup_mode == "Capture via Counter Camera":
                sup_cam = st.camera_input("Capture wholesaler bill", key=f"sup_cam_{rver}")
                if sup_cam is not None:
                    sup_img_bytes = sup_cam.getvalue()
            elif sup_mode == "Upload Supplier Bill Photo":
                sup_up = st.file_uploader("Upload Supplier Challan (JPG/PNG)", type=["jpg", "jpeg", "png"], key=f"sup_up_{rver}")
                if sup_up is not None:
                    sup_img_bytes = sup_up.getvalue()
            else:
                sup_text = st.text_area(
                    "Supplier Delivery Items:",
                    placeholder="e.g., Received 20 piece Havells 32A DP MCB and 15 piece 20W LED Tube Light Batten 4ft",
                    height=85,
                    key=f"sup_txt_{rver}",
                )

            if st.button("Extract Incoming Stock Items", type="primary", use_container_width=True):
                if not sup_text.strip() and sup_img_bytes is None:
                    st.warning("Provide a supplier bill image or delivery text first.")
                else:
                    with st.spinner("Reading supplier delivery bill..."):
                        sup_res, _ = extract_order_json(
                            catalog_names=catalog_names_t2,
                            raw_text=sup_text,
                            image_bytes=sup_img_bytes,
                        )
                    parsed_restock = []
                    for it in sup_res.get("items", []):
                        mname = str(it.get("matched_item_name", "")).strip()
                        if mname in catalog_names_t2:
                            parsed_restock.append(
                                {
                                    "item_name": mname,
                                    "add_qty": max(1, int(it.get("quantity", 1) or 1)),
                                }
                            )
                    st.session_state["scanned_restock_items"] = parsed_restock
                    if not parsed_restock:
                        st.warning("No matching catalog SKUs detected in the supplier slip.")
                    else:
                        st.rerun()

        with sc_col2:
            scanned_list = st.session_state["scanned_restock_items"]
            if not scanned_list:
                st.info("Extracted wholesaler items will appear here for 1-click inventory addition.")
            else:
                st.markdown("**Detected Incoming Stock:**")
                edited_restock = []
                for idx_r, r_it in enumerate(scanned_list):
                    rc1, rc2 = st.columns([2, 1])
                    chosen_r_sku = rc1.selectbox(
                        "Catalog SKU",
                        options=catalog_names_t2,
                        index=catalog_names_t2.index(r_it["item_name"]),
                        key=f"rsku_{rver}_{idx_r}",
                    )
                    chosen_r_qty = rc2.number_input(
                        "Add Qty",
                        min_value=1,
                        value=int(r_it["add_qty"]),
                        step=1,
                        key=f"rqty_{rver}_{idx_r}",
                    )
                    edited_restock.append({"item_name": chosen_r_sku, "add_qty": chosen_r_qty})

                if st.button("Confirm & Add Stock to Inventory", type="primary", use_container_width=True):
                    notes = add_restock_items(selected_shop_id, edited_restock)
                    st.session_state["scanned_restock_items"] = []
                    st.session_state["restock_version"] += 1
                    st.success("Inventory Restocked: " + " | ".join(notes))
                    st.rerun()

    with st.container(border=True):
        u1, u2 = st.columns([2.5, 1])
        new_upi_val = u1.text_input("Merchant Settlement VPA / UPI ID (Embedded on Invoices & QR)", value=active_shop_upi)
        if u2.button("Update VPA", use_container_width=True):
            if new_upi_val.strip():
                update_shop_upi(selected_shop_id, new_upi_val)
                st.success(f"Updated Merchant VPA to `{new_upi_val.strip()}`.")
                st.rerun()

    k1, k2, k3 = st.columns(3)
    k1.metric("Active Catalog SKUs", len(inv_df))
    low_items = get_low_stock_items(selected_shop_id, threshold=5)
    k2.metric("Reorder Threshold Alerts", len(low_items))
    total_val = float((inv_df["unit_price"] * inv_df["stock_qty"]).sum())
    k3.metric("Total Inventory Valuation", f"Rs. {total_val:,.2f}")

    edited_inv_df = st.data_editor(
        inv_df,
        use_container_width=True,
        hide_index=True,
        disabled=["item_id", "item_name", "category", "unit"],
        column_config={
            "unit_price": st.column_config.NumberColumn("Current Unit Rate (Rs.)", min_value=1.0, step=5.0, format="%.2f"),
            "gst_percent": st.column_config.NumberColumn("GST Rate %", min_value=0.0, max_value=28.0, step=1.0),
            "stock_qty": st.column_config.NumberColumn("Closing Stock", min_value=0, step=1),
        },
        key=f"rate_editor_{selected_shop_id}",
    )

    r_btn1, r_btn2 = st.columns([1.2, 1.5])
    if r_btn1.button("Commit Rate & Stock Updates", type="primary", use_container_width=True):
        rows_updated = update_daily_rates(selected_shop_id, edited_inv_df)
        st.success(f"Committed updated rates and inventory levels for {rows_updated} SKUs.")
        st.rerun()

    rate_lines = [f"- {r['item_name']}: Rs. {r['unit_price']:,.0f}/{r['unit']}" for _, r in inv_df.iterrows()]
    broadcast_msg = f"Daily Rate Schedule — {active_shop_name}:\n" + "\n".join(rate_lines)
    r_btn2.link_button("Share Daily Rate Sheet via WhatsApp", url=f"https://wa.me/?text={quote(broadcast_msg)}", use_container_width=True)

    st.markdown("---")
    if low_items:
        restock_lines = [f"- {x['item_name']} (Available: {x['stock_qty']} {x['unit']}) -> Reorder 25 {x['unit']}s" for x in low_items]
        restock_msg = f"Purchase Requisition from {active_shop_name}:\n" + "\n".join(restock_lines)
        with st.expander(f"Supplier Requisition Draft ({len(low_items)} SKUs below threshold)", expanded=True):
            st.text_area("Supplier Purchase Order Summary:", value=restock_msg, height=100)
            st.link_button("Transmit Requisition via WhatsApp", url=f"https://wa.me/?text={quote(restock_msg)}")

    up_col, tmpl_col = st.columns([2, 1])
    with up_col:
        csv_file = st.file_uploader("Import Store Catalog CSV", type=["csv"], key=f"csv_{selected_shop_id}")
        if csv_file and st.button("Import Catalog into Database"):
            try:
                rows_loaded = import_inventory_csv(selected_shop_id, csv_file.getvalue())
                st.success(f"Imported {rows_loaded} SKUs into {active_shop_name}.")
                st.rerun()
            except Exception as e:
                st.error(f"CSV Validation Error: {e}")

    with tmpl_col:
        st.caption("Export current rate schedule:")
        st.download_button(
            "Export Catalog & Rate CSV",
            data=inv_df.to_csv(index=False).encode("utf-8"),
            file_name=f"{selected_shop_id}_rates.csv",
            mime="text/csv",
            use_container_width=True,
        )


# ==============================================================================
# TAB 3: MONTHLY STATISTICS, DIGITAL UDHAAR LEDGER & SEAL VERIFICATION
# ==============================================================================
with tab_audit:
    st.subheader(f"Monthly Order Statistics & Credit (Udhaar) Ledger — {active_shop_name}")
    orders_df = get_orders_df(selected_shop_id)
    comp_df = get_complaints_df(selected_shop_id)
    credit_df = get_credit_ledger_df(selected_shop_id)

    if orders_df.empty:
        st.info(f"No orders recorded for {active_shop_name} yet. Approve an order in Tab 1 to view monthly statistics.")
    else:
        now = datetime.now()
        this_ym = now.strftime("%Y-%m")
        prev_month_dt = now.replace(day=1) - timedelta(days=1)
        prev_ym = prev_month_dt.strftime("%Y-%m")

        this_month_name = now.strftime("%b %Y")
        prev_month_name = prev_month_dt.strftime("%b %Y")

        orders_df["ym"] = orders_df["timestamp"].str.slice(0, 7)
        orders_df["Month"] = pd.to_datetime(orders_df["timestamp"]).dt.strftime("%b %Y")

        approved_df = orders_df[orders_df["status"] == "APPROVED"]
        this_month_app = approved_df[approved_df["ym"] == this_ym]
        prev_month_app = approved_df[approved_df["ym"] == prev_ym]

        this_month_sales = float(this_month_app["grand_total"].sum())
        prev_month_sales = float(prev_month_app["grand_total"].sum())
        month_diff = this_month_sales - prev_month_sales
        month_pct = ((month_diff / prev_month_sales) * 100.0) if prev_month_sales > 0 else 0.0

        this_month_paid = float(
            this_month_app[this_month_app["payment_status"].str.contains("PAID", na=False)]["grand_total"].sum()
        )
        pending_credit_total = float(credit_df["grand_total"].sum()) if not credit_df.empty else 0.0
        total_time_saved = float(approved_df["time_saved_mins"].sum())

        m1, m2, m3, m4 = st.columns(4)
        m1.metric(
            f"This Month ({this_month_name})",
            f"Rs. {this_month_sales:,.2f}",
            delta=f"{month_diff:+,.2f} ({month_pct:+.1f}%) vs {prev_month_name}",
        )
        m2.metric(
            f"Previous Month ({prev_month_name})",
            f"Rs. {prev_month_sales:,.2f}",
            delta=f"{len(prev_month_app)} Approved Orders",
            delta_color="off",
        )
        m3.metric(
            "Pending Credit (Udhaar)",
            f"Rs. {pending_credit_total:,.2f}",
            delta=f"{len(credit_df)} Pending Invoices" if not credit_df.empty else "All Settled",
            delta_color="off",
        )
        m4.metric(
            "Total Time Saved",
            f"{total_time_saved:.1f} mins",
            delta=f"Rs. {this_month_paid:,.0f} UPI Settled",
            delta_color="off",
        )

        if HAS_PLOTLY:
            ch1, ch2 = st.columns(2, gap="medium")
            with ch1:
                monthly_summary = (
                    approved_df.groupby(["ym", "Month"], as_index=False)
                    .agg(Total_Amount=("grand_total", "sum"), Orders_Count=("order_id", "count"))
                    .sort_values("ym")
                )
                monthly_summary["Period"] = monthly_summary["ym"].apply(
                    lambda x: f"This Month ({this_month_name})"
                    if x == this_ym
                    else (f"Previous Month ({prev_month_name})" if x == prev_ym else x)
                )
                fig_month = px.bar(
                    monthly_summary,
                    x="Period",
                    y="Total_Amount",
                    color="Period",
                    text_auto=".2s",
                    title="Month-Wise Total Order Amount (Previous vs. This Month)",
                    labels={"Period": "Month", "Total_Amount": "Total Order Amount (Rs.)"},
                    color_discrete_sequence=["#64748B", "#1D4ED8", "#16A34A"],
                )
                fig_month.update_layout(showlegend=False)
                st.plotly_chart(fig_month, use_container_width=True)

            with ch2:
                fig_orders = px.bar(
                    orders_df.sort_values("timestamp"),
                    x="order_id",
                    y="grand_total",
                    color="payment_status",
                    title="Order-Wise Amount & Payment Status",
                    labels={
                        "order_id": "Order ID",
                        "grand_total": "Order Amount (Rs.)",
                        "payment_status": "Payment Status",
                    },
                    color_discrete_map={
                        "PAID (UPI)": "#16A34A",
                        "CREDIT (UDHAAR)": "#2563EB",
                        "UNPAID": "#F59E0B",
                        "PARTIAL REFUND": "#DC2626",
                        "N/A": "#94A3B8",
                    },
                )
                st.plotly_chart(fig_orders, use_container_width=True)

        st.markdown("---")
        st.markdown("#### Digital Credit (Udhaar) & Pending Receivables Desk")
        if credit_df.empty:
            st.success("Zero pending credit balances! All approved invoices have been settled.")
        else:
            st.dataframe(
                credit_df[["order_id", "timestamp", "customer_name", "customer_phone", "payment_status", "grand_total"]],
                use_container_width=True,
                hide_index=True,
            )
            cr_c1, cr_c2, cr_c3, cr_c4 = st.columns([1.4, 1.3, 1.2, 1.1])
            sel_cred_oid = cr_c1.selectbox("Select Pending Credit Invoice:", options=credit_df["order_id"].tolist())
            cred_row = credit_df[credit_df["order_id"] == sel_cred_oid].iloc[0]
            c_rem_msg = (
                f"Greetings {cred_row['customer_name']}, friendly payment reminder from {active_shop_name}. "
                f"Invoice {sel_cred_oid} for Rs. {float(cred_row['grand_total']):,.2f} is pending. "
                f"Kindly pay via UPI ID: {active_shop_upi}."
            )
            digits_c = "".join(ch for ch in str(cred_row["customer_phone"] or "") if ch.isdigit())
            c_wa_url = (
                f"https://wa.me/91{digits_c}?text={quote(c_rem_msg)}"
                if len(digits_c) == 10
                else f"https://wa.me/?text={quote(c_rem_msg)}"
            )
            cr_c2.link_button("Send WhatsApp Reminder", url=c_wa_url, use_container_width=True)
            if cr_c3.button("Generate Kannada Reminder", use_container_width=True):
                st.session_state["credit_voice_clip"] = generate_credit_reminder_audio(
                    str(cred_row["customer_name"]),
                    float(cred_row["grand_total"]),
                    sel_cred_oid,
                    active_shop_name,
                    lang_code="kn",
                )
            if cr_c4.button("Mark Credit Settled (Paid)", type="primary", use_container_width=True):
                update_order_payment_status(sel_cred_oid, "PAID (UPI)")
                st.session_state["credit_voice_clip"] = None
                st.success(f"Invoice {sel_cred_oid} marked PAID (UPI)!")
                st.rerun()

            if st.session_state.get("credit_voice_clip"):
                st.audio(st.session_state["credit_voice_clip"], format="audio/mp3")

        st.markdown("---")
        st.markdown("#### Complete Order & Payment Audit Ledger")
        display_cols = [
            "order_id",
            "Month",
            "timestamp",
            "customer_name",
            "status",
            "payment_status",
            "grand_total",
            "audit_hash",
        ]
        st.dataframe(orders_df[display_cols], use_container_width=True, hide_index=True)

    st.markdown("---")
    with st.container(border=True):
        st.markdown("#### Cryptographic Document Verification (SHA-256 Seal Check)")
        st.caption("Validate the authenticity and integrity of any issued invoice using its Order ID and 16-character SHA-256 Seal.")
        v1, v2, v3 = st.columns([1.2, 1.5, 1])
        v_oid = v1.text_input("Order ID", placeholder="e.g., ORD-142510")
        v_hash = v2.text_input("SHA-256 Verification Seal", placeholder="e.g., A9F3C21B84E109D2")
        if v3.button("Verify Authenticity", type="primary", use_container_width=True):
            if not v_oid.strip() or not v_hash.strip():
                st.warning("Please provide both Order ID and SHA-256 Verification Seal.")
            else:
                ok, msg = verify_order_seal(v_oid, v_hash)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)


# ==============================================================================
# TAB 4: POST-DELIVERY CLAIMS, REPLACEMENTS & RETURNS MANAGEMENT
# ==============================================================================
with tab_defects:
    st.subheader(f"Post-Delivery Claims & Returns Management — {active_shop_name}")
    st.caption("Validate post-delivery product defects against original invoices and authorize inventory replacements or UPI credit adjustments.")

    orders_df = get_orders_df(selected_shop_id)
    approved_orders = orders_df[orders_df["status"] == "APPROVED"] if not orders_df.empty else pd.DataFrame()
    inv_df = get_inventory_df(selected_shop_id)
    inv_lookup = {row["item_name"]: row for _, row in inv_df.iterrows()}

    c_left, c_right = st.columns([1.15, 1], gap="large")

    with c_left:
        with st.container(border=True):
            st.markdown("#### Register Product Return / Damage Claim")

            if approved_orders.empty:
                st.info("Authorize at least one client invoice in Tab 1 before registering a post-delivery claim.")
            else:
                order_choices = approved_orders["order_id"].tolist()
                selected_oid = st.selectbox("Reference Invoice / Order ID", options=order_choices)
                ord_row = approved_orders[approved_orders["order_id"] == selected_oid].iloc[0]
                ord_items = json.loads(ord_row["items_json"])

                st.caption(f"Client: **{ord_row['customer_name']}** | Invoice Total: **Rs. {float(ord_row['grand_total']):,.2f}** | Seal: `{ord_row['audit_hash']}`")

                item_names_in_order = [it["item_name"] for it in ord_items]
                def_item = st.selectbox("Affected Line Item", options=item_names_in_order)
                matched_line = next((x for x in ord_items if x["item_name"] == def_item), ord_items[0])

                max_q = max(1, int(matched_line["approved_qty"]))
                def_qty = st.number_input("Claim Quantity", min_value=1, max_value=max_q, value=1, step=1)
                def_reason = st.text_input(
                    "Inspection / Defect Remarks",
                    value="Manufacturing defect / transit damage reported upon inspection",
                )
                resolution_choice = st.radio(
                    "Authorized Resolution Action:",
                    ["FREE REPLACEMENT", "UPI REFUND / CREDIT NOTE"],
                    horizontal=True,
                )

                unit_rate_incl_gst = float(matched_line["unit_price"]) * (1 + float(matched_line["gst_percent"]) / 100.0)
                refund_val = round(def_qty * unit_rate_incl_gst, 2)
                avail_now = int(inv_lookup[def_item]["stock_qty"]) if def_item in inv_lookup else 0

                if resolution_choice == "FREE REPLACEMENT":
                    st.info(f"Available Inventory for **{def_item}**: **{avail_now}** units. Authorizing will allocate **{def_qty}** replacement unit(s) at zero charge.")
                else:
                    st.info(f"Credit Note / UPI Refund Value (incl. GST): **Rs. {refund_val:,.2f}**")

                if st.button("Authorize Claim & Issue Notice", type="primary", use_container_width=True):
                    if resolution_choice == "FREE REPLACEMENT" and avail_now < def_qty:
                        st.error(f"Insufficient inventory ({avail_now} available) for direct replacement. Select UPI Refund / Credit Note.")
                    else:
                        comp_id, comp_seal = resolve_defect_complaint(
                            shop_id=selected_shop_id,
                            order_id=selected_oid,
                            customer_name=str(ord_row["customer_name"]),
                            item_name=def_item,
                            defect_qty=int(def_qty),
                            reason=def_reason,
                            resolution=resolution_choice,
                            refund_amount=0.0 if resolution_choice == "FREE REPLACEMENT" else refund_val,
                        )
                        wa_comp_msg = (
                            f"Dear {ord_row['customer_name']}, your product claim ({comp_id}) against Order {selected_oid} "
                            f"({def_qty} {def_item}) has been authorized by {active_shop_name}.\n"
                            f"Resolution: {resolution_choice}"
                            + (f" (Rs. {refund_val:,.2f})" if resolution_choice != "FREE REPLACEMENT" else " (Rs. 0.00 - Replacement Scheduled)")
                            + f"\nVerification Seal: {comp_seal}"
                        )
                        st.session_state["last_complaint_notice"] = {
                            "comp_id": comp_id,
                            "comp_seal": comp_seal,
                            "wa_msg": wa_comp_msg,
                            "wa_url": f"https://wa.me/?text={quote(wa_comp_msg)}",
                        }
                        st.rerun()

    with c_right:
        if "last_complaint_notice" in st.session_state:
            notice = st.session_state["last_complaint_notice"]
            st.success(f"Claim **{notice['comp_id']}** Authorized | Audit Seal: `{notice['comp_seal']}`")
            st.text_area("Customer Resolution Notice:", value=notice["wa_msg"], height=110)
            st.link_button("Transmit Resolution via WhatsApp", url=notice["wa_url"], use_container_width=True)

        st.markdown("#### Authorized Claims & Returns Register")
        comp_df = get_complaints_df(selected_shop_id)
        if comp_df.empty:
            st.caption("No post-delivery claims recorded for this storefront.")
        else:
            st.dataframe(
                comp_df[["complaint_id", "order_id", "customer_name", "item_name", "defect_qty", "resolution", "refund_amount", "audit_hash"]],
                use_container_width=True,
                hide_index=True,
            )