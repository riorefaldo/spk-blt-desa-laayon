import hashlib
import io
import json
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ============================================================
# KONFIGURASI & TEMA SPK BLT DESA LAAYON (METODE SAW)
# ============================================================
st.set_page_config(
    page_title="SPK BLT Desa Laayon — Metode SAW",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_FILE = "spk_blt_laayon_db.json"
DUSUN_LIST = ["Kandang Batu", "Tangsi Jaya"]

# Password default admin: laayon2026 (disimpan dalam bentuk hash SHA-256)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = hashlib.sha256("laayon2026".encode("utf-8")).hexdigest()

DEFAULT_KRITERIA = [
    {"kode": "C1", "nama": "Desil Kesejahteraan (1–10)", "atribut": "Cost", "bobot": 0.25},
    {"kode": "C2", "nama": "Penghasilan Bulanan", "atribut": "Cost", "bobot": 0.20},
    {"kode": "C3", "nama": "Jumlah Tanggungan (Orang)", "atribut": "Benefit", "bobot": 0.15},
    {"kode": "C4", "nama": "Kelayakan Rumah", "atribut": "Benefit", "bobot": 0.15},
    {"kode": "C5", "nama": "Tanggungan Disabilitas (Orang)", "atribut": "Benefit", "bobot": 0.15},
    {"kode": "C6", "nama": "Nilai Aset (Rp)", "atribut": "Cost", "bobot": 0.10},
]

PENGHASILAN_LABELS = {
    1: "< Rp500.000 / bulan",
    2: "Rp500.000 – Rp1.000.000 / bulan",
    3: "Rp1.000.001 – Rp2.000.000 / bulan",
    4: "> Rp2.000.000 / bulan",
}

RUMAH_LABELS = {
    1: "Layak huni (permanen)",
    2: "Kurang layak (semi permanen)",
    3: "Tidak layak huni (dinding/lantai rusak)",
    4: "Sangat tidak layak / darurat",
}

INITIAL_WARGA = [
    {"id": 1, "nik": "1106071204850001", "kk": "1106071801140021", "nama": "Sujatmiko", "hp": "081269001122", "email": "sujatmiko@example.com", "dusun": "Kandang Batu", "sumber": "Admin", "status": "Terverifikasi", "c1": 1, "c2": 1, "c3": 6, "c4": 4, "c5": 2, "dis_desc": "Lansia & disabilitas fisik", "c6": 500000, "aset_desc": "Sepeda tua"},
    {"id": 2, "nik": "1106071408820004", "kk": "1106071801140045", "nama": "Ahmad Marzuki", "hp": "082277883344", "email": "ahmad.marzuki@example.com", "dusun": "Kandang Batu", "sumber": "Warga Mandiri", "status": "Terverifikasi", "c1": 1, "c2": 1, "c3": 4, "c4": 3, "c5": 1, "dis_desc": "Disabilitas ringan", "c6": 1500000, "aset_desc": "1 motor tua"},
    {"id": 3, "nik": "1106072510760001", "kk": "1106071801140062", "nama": "Siti Aminah", "hp": "085260119988", "email": "siti.aminah@example.com", "dusun": "Tangsi Jaya", "sumber": "Warga Mandiri", "status": "Terverifikasi", "c1": 2, "c2": 1, "c3": 5, "c4": 3, "c5": 0, "dis_desc": "Tidak ada", "c6": 1000000, "aset_desc": "TV tabung & kipas"},
    {"id": 4, "nik": "1106072201730002", "kk": "1106071801140081", "nama": "M. Yusuf", "hp": "081360445566", "email": "m.yusuf@example.com", "dusun": "Tangsi Jaya", "sumber": "Admin", "status": "Terverifikasi", "c1": 2, "c2": 2, "c3": 4, "c4": 3, "c5": 1, "dis_desc": "Tunanetra", "c6": 3000000, "aset_desc": "1 motor bekas"},
    {"id": 5, "nik": "1106071809750005", "kk": "1106071801140092", "nama": "Nurhayati", "hp": "082165778899", "email": "nurhayati@example.com", "dusun": "Tangsi Jaya", "sumber": "Warga Mandiri", "status": "Terverifikasi", "c1": 3, "c2": 2, "c3": 4, "c4": 2, "c5": 0, "dis_desc": "Tidak ada", "c6": 2500000, "aset_desc": "Motor bekas & kulkas"},
    {"id": 6, "nik": "1106072205800001", "kk": "1106071801140103", "nama": "Bambang S.", "hp": "085370112233", "email": "bambang.s@example.com", "dusun": "Kandang Batu", "sumber": "Warga Mandiri", "status": "Terverifikasi", "c1": 3, "c2": 2, "c3": 3, "c4": 3, "c5": 1, "dis_desc": "Disabilitas fisik", "c6": 3500000, "aset_desc": "1 motor bekas"},
    {"id": 7, "nik": "1106071003810007", "kk": "1106071801140119", "nama": "Cut Rosmawati", "hp": "081260998877", "email": "cut.rosmawati@example.com", "dusun": "Tangsi Jaya", "sumber": "Admin", "status": "Terverifikasi", "c1": 4, "c2": 3, "c3": 3, "c4": 2, "c5": 0, "dis_desc": "Tidak ada", "c6": 5000000, "aset_desc": "Motor & elektronik"},
    {"id": 8, "nik": "1106070506900003", "kk": "1106071801140132", "nama": "Joko Prasetyo", "hp": "082361223311", "email": "joko.prasetyo@example.com", "dusun": "Kandang Batu", "sumber": "Warga Mandiri", "status": "Terverifikasi", "c1": 6, "c2": 3, "c3": 2, "c4": 1, "c5": 0, "dis_desc": "Tidak ada", "c6": 12000000, "aset_desc": "Motor baru"},
    {"id": 9, "nik": "1106071908880006", "kk": "1106071801140148", "nama": "Mariatun", "hp": "085261887766", "email": "mariatun@example.com", "dusun": "Tangsi Jaya", "sumber": "Admin", "status": "Terverifikasi", "c1": 8, "c2": 4, "c3": 1, "c4": 1, "c5": 0, "dis_desc": "Tidak ada", "c6": 45000000, "aset_desc": "Toko kecil & motor"},
    {"id": 10, "nik": "1106073001920002", "kk": "1106071801140155", "nama": "Abdul Halim", "hp": "081377554433", "email": "abdul.halim@example.com", "dusun": "Kandang Batu", "sumber": "Warga Mandiri", "status": "Menunggu", "c1": 2, "c2": 1, "c3": 4, "c4": 3, "c5": 0, "dis_desc": "Tidak ada", "c6": 1200000, "aset_desc": "Tidak ada kendaraan"},
    {"id": 11, "nik": "1106072811870009", "kk": "1106071801140169", "nama": "Sri Wahyuni", "hp": "082269551100", "email": "sri.wahyuni@example.com", "dusun": "Tangsi Jaya", "sumber": "Warga Mandiri", "status": "Menunggu", "c1": 5, "c2": 2, "c3": 3, "c4": 2, "c5": 1, "dis_desc": "Disabilitas rungu", "c6": 4000000, "aset_desc": "1 motor bekas"},
]

# Custom CSS (Palet Hijau Zamrud #0F766E + #F8FAFC)
st.markdown(
    """
    <style>
    .stApp { background-color: #F8FAFC; color: #1E293B; }
    .hero-card {
        background: linear-gradient(135deg, #0F766E 0%, #0D9488 100%);
        color: white; padding: 1.5rem 1.75rem; border-radius: 14px;
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
        padding: 1rem 1.25rem; box-shadow: 0 2px 6px rgba(15,23,42,0.03);
    }
    .kpi-label { font-size: 0.78rem; color: #64748B; font-weight: 600; }
    .kpi-val { font-size: 1.65rem; font-weight: 800; color: #0F172A; margin-top: 0.15rem; }
    .kpi-sub { font-size: 0.75rem; color: #0F766E; font-weight: 600; margin-top: 0.15rem; }
    .badge-ok { background:#DCFCE7; color:#15803D; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:700; }
    .badge-warn { background:#FEF3C7; color:#B45309; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:700; }
    .badge-err { background:#FEE2E2; color:#B91C1C; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:700; }
    /* Primary buttons (button, form submit, download button) -> Emerald #0F766E */
    div.stButton > button[kind="primary"],
    div.stFormSubmitButton > button[kind="primary"],
    div.stDownloadButton > button[kind="primary"],
    button[data-testid="stBaseButton-primary"],
    button[data-testid="stBaseButton-primaryFormSubmit"],
    button[data-testid="baseButton-primary"],
    button[data-testid="baseButton-primaryFormSubmit"] {
        background-color: #0F766E !important;
        border-color: #0F766E !important;
        color: #FFFFFF !important;
        border-radius: 8px !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stFormSubmitButton > button[kind="primary"]:hover,
    div.stDownloadButton > button[kind="primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
    button[data-testid="baseButton-primary"]:hover,
    button[data-testid="baseButton-primaryFormSubmit"]:hover {
        background-color: #0D9488 !important;
        border-color: #0D9488 !important;
        color: #FFFFFF !important;
    }
    /* Active tab text & underline -> Emerald #0F766E */
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #0F766E !important;
        font-weight: 700 !important;
    }
    div[data-baseweb="tab-highlight"] {
        background-color: #0F766E !important;
    }
    /* Radio, checkbox & slider accent -> Emerald #0F766E */
    input[type="radio"]:checked,
    input[type="checkbox"]:checked {
        accent-color: #0F766E !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# HELPER PENYIMPANAN DATABASE LOKAL (JSON)
# ============================================================
def default_db() -> Dict:
    default_deadline = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%dT23:59")
    return {
        "kriteria": DEFAULT_KRITERIA,
        "warga": INITIAL_WARGA,
        "kuota": 6,
        "cadangan_count": 2,
        "is_final": False,
        "deadline": default_deadline,
        "next_id": 12,
    }


def load_db() -> Dict:
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "warga" in data and "kriteria" in data:
                return data
        except Exception:
            pass
    db = default_db()
    save_db(db)
    return db


def save_db(db: Dict) -> None:
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


if "db" not in st.session_state:
    st.session_state.db = load_db()
if "role" not in st.session_state:
    st.session_state.role = None  # None | 'admin' | 'warga'
if "editing_warga_id" not in st.session_state:
    st.session_state.editing_warga_id = None
if "admin_preview" not in st.session_state:
    st.session_state.admin_preview = False

db = st.session_state.db


def is_registration_closed() -> bool:
    if db.get("is_final", False):
        return True
    dl_str = db.get("deadline", "")
    if not dl_str:
        return False
    try:
        dl = datetime.fromisoformat(dl_str)
        return datetime.now() > dl
    except ValueError:
        return False


def format_deadline_label(dl_str: str) -> str:
    try:
        dl = datetime.fromisoformat(dl_str)
        return dl.strftime("%d %b %Y, %H:%M WIB")
    except ValueError:
        return dl_str


def hash_password(pwd: str) -> str:
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()


def valid_nik_kk(val: str) -> bool:
    return bool(re.fullmatch(r"\d{16}", val.strip()))


def valid_hp(val: str) -> bool:
    return bool(re.fullmatch(r"08\d{8,12}", val.strip()))


def valid_email(val: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", val.strip()))


def parse_rupiah(val: str) -> int:
    digits = re.sub(r"[^0-9]", "", str(val or ""))
    return int(digits) if digits else 0


def format_rupiah_input(num: int) -> str:
    return f"{int(num):,}" if num else "0"


def inject_rupiah_formatter() -> None:
    """Auto-format koma ribuan secara langsung saat mengetik Perkiraan Nilai Aset (puluhan s.d. triliunan)."""
    components.html(
        """
        <script>
        (function() {
          const doc = window.parent.document;
          const nativeSetter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, 'value').set;
          function attachFormatter() {
            const inputs = doc.querySelectorAll('input[type="text"]');
            inputs.forEach((el) => {
              const label = (el.getAttribute('aria-label') || '');
              if (!label.includes('Perkiraan Nilai Aset') || el.dataset.rpBound === '1') return;
              el.dataset.rpBound = '1';
              el.setAttribute('inputmode', 'numeric');
              el.addEventListener('input', function() {
                const raw = el.value.replace(/[^0-9]/g, '');
                const formatted = raw ? BigInt(raw).toLocaleString('en-US') : '';
                if (el.value !== formatted) {
                  nativeSetter.call(el, formatted);
                  el.dispatchEvent(new Event('input', { bubbles: true }));
                }
              });
            });
          }
          attachFormatter();
          const observer = new MutationObserver(attachFormatter);
          observer.observe(doc.body, { childList: true, subtree: true });
        })();
        </script>
        """,
        height=0,
        width=0,
    )


# ============================================================
# MESIN PERHITUNGAN SAW
# ============================================================
def compute_saw() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict]:
    verified = [w for w in db["warga"] if w["status"] == "Terverifikasi"]
    kriteria = db["kriteria"]
    keys = ["c1", "c2", "c3", "c4", "c5", "c6"]
    if not verified:
        empty = pd.DataFrame()
        return empty, empty, empty, empty, {}

    # Nilai X mentah (untuk Cost, nilai 0 pada Aset diamankan ke 1 agar tidak pembagian nol)
    x_rows = []
    r_rows = []
    v_rows = []
    meta = {}

    for i, key in enumerate(keys):
        atribut = kriteria[i]["atribut"]
        bobot = float(kriteria[i]["bobot"])
        raw_vals = [float(w[key]) for w in verified]
        safe_vals = [max(v, 1.0) if atribut == "Cost" else v for v in raw_vals]
        meta[key] = {
            "kode": kriteria[i]["kode"],
            "atribut": atribut,
            "bobot": bobot,
            "max": max(safe_vals) if safe_vals else 1.0,
            "min": min(safe_vals) if safe_vals else 1.0,
        }

    for idx, w in enumerate(verified):
        alt = f"A{idx + 1}"
        xr = {"Kode": alt, "Nama": w["nama"], "Desil": w["c1"]}
        rr = {"Kode": alt, "Nama": w["nama"], "Desil": w["c1"]}
        vr = {"Kode": alt, "Nama": w["nama"]}
        total_v = 0.0
        for key in keys:
            m = meta[key]
            raw_val = float(w[key])
            x_val = max(raw_val, 1.0) if m["atribut"] == "Cost" else raw_val
            xr[m["kode"]] = raw_val
            if m["atribut"] == "Benefit":
                r_val = (x_val / m["max"]) if m["max"] > 0 else 0.0
            else:
                r_val = (m["min"] / x_val) if x_val > 0 else 0.0
            wr_val = r_val * m["bobot"]
            rr[m["kode"]] = round(r_val, 4)
            vr[f"w×{m['kode']}"] = round(wr_val, 4)
            total_v += wr_val
        vr["Skor Akhir (V)"] = round(total_v, 4)
        vr["_id"] = w["id"]
        x_rows.append(xr)
        r_rows.append(rr)
        v_rows.append(vr)

    df_x = pd.DataFrame(x_rows)
    df_r = pd.DataFrame(r_rows)
    df_v = pd.DataFrame(v_rows)

    w_map = {w["id"]: w for w in verified}
    ranking_records = []
    for vr in v_rows:
        w = w_map[vr["_id"]]
        ranking_records.append(
            {
                "id": w["id"],
                "Kode": vr["Kode"],
                "NIK": w["nik"],
                "No. KK": w["kk"],
                "Nama": w["nama"],
                "No. HP / WA": w["hp"],
                "Email": w.get("email", "-"),
                "Dusun": w["dusun"],
                "Desil": w["c1"],
                "Skor Akhir (V)": vr["Skor Akhir (V)"],
                "Status Verifikasi": w["status"],
            }
        )
    df_rank = pd.DataFrame(ranking_records).sort_values(by="Skor Akhir (V)", ascending=False).reset_index(drop=True)
    df_rank.insert(0, "Rank", df_rank.index + 1)

    kuota = int(db.get("kuota", 6))
    cad = int(db.get("cadangan_count", 2))

    def label_kelayakan(rank_num: int) -> str:
        if rank_num <= kuota:
            return "Layak"
        if rank_num <= kuota + cad:
            return "Cadangan"
        return "Tidak Layak"

    df_rank["Status Kelayakan"] = df_rank["Rank"].apply(label_kelayakan)
    df_v_clean = df_v.drop(columns=["_id"]).sort_values(by="Skor Akhir (V)", ascending=False).reset_index(drop=True)
    return df_x, df_r, df_v_clean, df_rank, meta


def generate_excel_bytes() -> bytes:
    df_x, df_r, df_v, df_rank, _ = compute_saw()
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # Sheet 1: Rekap Final
        s1 = df_rank.drop(columns=["id"], errors="ignore").copy()
        if not s1.empty:
            s1["Status Data"] = "FINAL" if db.get("is_final") else "DRAFT"
        s1.to_excel(writer, sheet_name="Rekap_Final", index=False)

        # Sheet 2: Data Warga & Desil lengkap
        s2_rows = []
        for idx, w in enumerate(db["warga"], start=1):
            s2_rows.append(
                {
                    "No": idx,
                    "NIK": w["nik"],
                    "No. KK": w["kk"],
                    "Nama": w["nama"],
                    "No. HP / WA": w["hp"],
                    "Email": w.get("email", "-"),
                    "Dusun": w["dusun"],
                    "Sumber": w["sumber"],
                    "Status Verifikasi": w["status"],
                    "C1 (Desil 1-10)": w["c1"],
                    "C2 (Penghasilan)": PENGHASILAN_LABELS.get(w["c2"], w["c2"]),
                    "C3 (Tanggungan Orang)": w["c3"],
                    "C4 (Kelayakan Rumah)": RUMAH_LABELS.get(w["c4"], w["c4"]),
                    "C5 (Jml Disabilitas)": w["c5"],
                    "Keterangan Disabilitas": w.get("dis_desc", "Tidak ada"),
                    "C6 (Nilai Aset Rp)": w["c6"],
                    "Deskripsi Aset": w.get("aset_desc", "Tidak ada"),
                }
            )
        pd.DataFrame(s2_rows).to_excel(writer, sheet_name="Data_Warga_Desil", index=False)

        # Sheet 3: Kriteria & Bobot
        s3_rows = [
            {
                "Kode": k["kode"],
                "Nama Kriteria": k["nama"],
                "Atribut": k["atribut"],
                "Bobot": k["bobot"],
                "Persentase (%)": f"{k['bobot'] * 100:.0f}%",
            }
            for k in db["kriteria"]
        ]
        pd.DataFrame(s3_rows).to_excel(writer, sheet_name="Kriteria_Bobot", index=False)

        # Sheet 4: Matriks Normalisasi R & Skor V
        if not df_r.empty and not df_v.empty:
            merged_saw = df_r.merge(df_v[["Kode", "Skor Akhir (V)"]], on="Kode", how="left")
            merged_saw.to_excel(writer, sheet_name="Matriks_SAW", index=False)
        else:
            pd.DataFrame().to_excel(writer, sheet_name="Matriks_SAW", index=False)
    output.seek(0)
    return output.getvalue()


# ============================================================
# HALAMAN 0: LOGIN (ADMIN DESA / PORTAL WARGA)
# ============================================================
def page_login():
    col_l, col_r = st.columns([1.15, 1], gap="large")
    with col_l:
        st.markdown(
            """
            <div class="hero-card" style="min-height: 360px; display:flex; flex-direction:column; justify-content:center;">
                <p style="font-size:13px; opacity:0.9; margin:0 0 8px 0;">🏛️ Pemerintah Desa Laayon • Tahun Anggaran 2026</p>
                <h1 style="margin:0; font-size:2.1rem; line-height:1.2;">SPK BLT Desa Laayon</h1>
                <p style="font-size:0.98rem; opacity:0.95; margin-top:12px;">
                    Sistem Pendukung Keputusan Pemilihan Penerima Bantuan Langsung Tunai menggunakan metode
                    <strong>Simple Additive Weighting (SAW)</strong>.
                </p>
                <ul style="margin-top:14px; padding-left:20px; font-size:0.92rem; line-height:1.7;">
                    <li>Pengajuan Mandiri Warga &amp; Edit Mandiri (verifikasi 4 digit akhir No. HP)</li>
                    <li>2 Dusun: Kandang Batu &amp; Tangsi Jaya • Skala Desil 1–10</li>
                    <li>Batas Terakhir Daftar, Verifikasi Admin, Backup JSON &amp; Excel Final (.xlsx)</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_r:
        st.markdown("### Masuk ke Sistem")
        tab_admin, tab_warga = st.tabs(["🔒 Admin Desa", "👥 Portal Warga"])

        with tab_admin:
            with st.form("login_admin_form"):
                username = st.text_input("Username", value="admin")
                password = st.text_input("Password", type="password", placeholder="Masukkan password")
                st.caption("Akun demo: `admin` / `laayon2026`")
                submitted = st.form_submit_button("Masuk sebagai Admin", type="primary", use_container_width=True)
                if submitted:
                    if username.strip() == ADMIN_USERNAME and hash_password(password.strip()) == ADMIN_PASSWORD_HASH:
                        st.session_state.admin_preview = False
                        st.session_state.role = "admin"
                        st.success("Berhasil masuk sebagai Admin Desa.")
                        st.rerun()
                    else:
                        st.error("Username atau password salah.")

        with tab_warga:
            closed = is_registration_closed()
            st.info(
                f"Warga dapat langsung mengisi data pengajuan mandiri tanpa password. "
                f"Batas akhir pendaftaran: **{format_deadline_label(db.get('deadline', ''))}** "
                f"({'Ditutup' if closed else 'Dibuka'})."
            )
            if st.button("Buka Portal Warga (Daftar / Cek Status)", type="primary", use_container_width=True):
                st.session_state.admin_preview = False
                st.session_state.role = "warga"
                st.rerun()


# ============================================================
# HALAMAN PORTAL WARGA (DAFTAR MANDIRI + EDIT MANDIRI + CEK)
# ============================================================
def page_portal_warga():
    top_l, top_r = st.columns([4, 1])
    with top_l:
        st.title("Portal Warga — BLT Desa Laayon")
        st.caption("Pengisian data mandiri calon penerima & pengecekan status pengajuan.")
    with top_r:
        if st.session_state.get("admin_preview", False):
            if st.button("⬅️ Kembali ke Beranda Admin", type="primary", use_container_width=True):
                st.session_state.editing_warga_id = None
                st.session_state.admin_preview = False
                st.session_state.role = "admin"
                st.rerun()
        else:
            if st.button("⬅️ Kembali ke Login", use_container_width=True):
                st.session_state.editing_warga_id = None
                st.session_state.role = None
                st.rerun()

    closed = is_registration_closed()
    dl_label = format_deadline_label(db.get("deadline", ""))
    if closed:
        reason = "Data telah difinalisasi Admin Desa." if db.get("is_final") else f"Batas waktu telah berakhir ({dl_label})."
        st.error(f"⛔ **Pendaftaran Ditutup.** {reason}")
    else:
        st.success(f"🗓️ **Pendaftaran Dibuka** — Batas Terakhir Daftar: **{dl_label}**")

    tab_form, tab_cek = st.tabs(["📝 Form Pengajuan Mandiri", "🔍 Cek Status & Edit Mandiri"])

    # --- TAB 1: FORM PENGAJUAN MANDIRI / EDIT MANDIRI ---
    with tab_form:
        inject_rupiah_formatter()
        edit_id = st.session_state.editing_warga_id
        existing = next((w for w in db["warga"] if w["id"] == edit_id), None) if edit_id else None

        if existing:
            st.warning(f"✏️ **Mode Edit Mandiri Aktif** — Sedang memperbaiki data **{existing['nama']}** (NIK: `{existing['nik']}`).")
            if st.button("Batal Edit"):
                st.session_state.editing_warga_id = None
                st.rerun()

        with st.form("form_warga_mandiri", clear_on_submit=False):
            st.subheader("1. Identitas Wajib")
            c_a, c_b = st.columns(2)
            with c_a:
                nik = st.text_input("NIK (16 Digit) *", value=existing["nik"] if existing else "", max_chars=16, disabled=bool(existing))
                nama = st.text_input("Nama Kepala Keluarga *", value=existing["nama"] if existing else "")
                dusun = st.selectbox(
                    "Dusun *",
                    DUSUN_LIST,
                    index=DUSUN_LIST.index(existing["dusun"]) if existing and existing["dusun"] in DUSUN_LIST else 0,
                )
            with c_b:
                kk = st.text_input("No. KK (16 Digit) *", value=existing["kk"] if existing else "", max_chars=16)
                hp = st.text_input("No. HP / WhatsApp *", value=existing["hp"] if existing else "", placeholder="Contoh: 081234567890")
                email = st.text_input("Email Aktif *", value=existing.get("email", "") if existing else "", placeholder="Contoh: nama@gmail.com")

            st.subheader("2. Data Penilaian Perangkingan SAW")
            p_a, p_b = st.columns(2)
            with p_a:
                c1 = st.selectbox(
                    "Desil Kesejahteraan (1–10) *",
                    list(range(1, 11)),
                    index=(int(existing["c1"]) - 1) if existing else 0,
                    format_func=lambda x: f"Desil {x}" + (" (Sangat Prioritas)" if x <= 2 else " (Prioritas)" if x <= 4 else " (Menengah)" if x <= 6 else " (Sejahtera)"),
                )
                c3 = st.number_input("Jumlah Tanggungan Keluarga (Orang) *", min_value=0, max_value=20, value=int(existing["c3"]) if existing else 0, step=1)
                aset_desc = st.text_input("Aset yang Dimiliki (Isi Sendiri) *", value=existing.get("aset_desc", "") if existing else "", placeholder="Contoh: Tidak ada / 1 motor bekas")
            with p_b:
                c2 = st.selectbox(
                    "Penghasilan Bulanan *",
                    list(PENGHASILAN_LABELS.keys()),
                    index=(int(existing["c2"]) - 1) if existing else 0,
                    format_func=lambda x: PENGHASILAN_LABELS[x],
                )
                c4 = st.selectbox(
                    "Kelayakan Rumah *",
                    list(RUMAH_LABELS.keys()),
                    index=(int(existing["c4"]) - 1) if existing else 0,
                    format_func=lambda x: RUMAH_LABELS[x],
                )
                c6_raw = st.text_input(
                    "Perkiraan Nilai Aset (Rp) *",
                    value=format_rupiah_input(int(existing["c6"])) if existing else "0",
                    placeholder="Contoh: 1,500,000 atau 2,500,000,000",
                    help="Koma ribuan muncul otomatis saat mengetik (mendukung hingga triliunan).",
                )

            st.markdown("**Tanggungan Disabilitas (Opsional / Isi Sendiri Kalau Ada)**")
            d_a, d_b = st.columns(2)
            with d_a:
                c5 = st.number_input("Jumlah Penyandang Disabilitas (Orang)", min_value=0, max_value=10, value=int(existing["c5"]) if existing else 0, step=1)
            with d_b:
                dis_desc = st.text_input("Keterangan / Jenis Disabilitas", value=existing.get("dis_desc", "") if existing else "", placeholder="Kosongkan jika tidak ada")

            btn_label = "Simpan Perubahan Data" if existing else "Kirim Pengajuan"
            submit = st.form_submit_button(btn_label, type="primary", disabled=closed, use_container_width=True)

            if submit:
                if closed:
                    st.error("Pendaftaran sudah ditutup.")
                elif not valid_nik_kk(nik):
                    st.error("NIK wajib terdiri dari tepat 16 digit angka.")
                elif not valid_nik_kk(kk):
                    st.error("No. KK wajib terdiri dari tepat 16 digit angka.")
                elif not nama.strip():
                    st.error("Nama Kepala Keluarga wajib diisi.")
                elif not valid_hp(hp):
                    st.error("No. HP / WhatsApp harus diawali 08 dan berisi 10–14 digit angka.")
                elif not valid_email(email):
                    st.error("Format email tidak valid. Contoh yang benar: nama@gmail.com")
                else:
                    payload = {
                        "nik": nik.strip(),
                        "kk": kk.strip(),
                        "nama": nama.strip(),
                        "hp": hp.strip(),
                        "email": email.strip().lower(),
                        "dusun": dusun,
                        "c1": int(c1),
                        "c2": int(c2),
                        "c3": int(c3),
                        "c4": int(c4),
                        "c5": int(c5),
                        "dis_desc": dis_desc.strip() if int(c5) > 0 and dis_desc.strip() else ("Ada" if int(c5) > 0 else "Tidak ada"),
                        "c6": parse_rupiah(c6_raw),
                        "aset_desc": aset_desc.strip() if aset_desc.strip() else "Tidak ada",
                    }
                    if existing:
                        for idx, w in enumerate(db["warga"]):
                            if w["id"] == existing["id"]:
                                db["warga"][idx] = {**w, **payload}
                                break
                        save_db(db)
                        st.session_state.editing_warga_id = None
                        st.success("Perubahan data Anda berhasil disimpan!")
                    else:
                        dup = next((w for w in db["warga"] if w["nik"] == nik.strip()), None)
                        if dup:
                            st.warning("NIK ini sudah terdaftar. Gunakan tab **Cek Status & Edit Mandiri** untuk memperbaiki data.")
                        else:
                            new_row = {
                                "id": db["next_id"],
                                "sumber": "Warga Mandiri",
                                "status": "Menunggu",
                                **payload,
                            }
                            db["next_id"] += 1
                            db["warga"].insert(0, new_row)
                            save_db(db)
                            st.success("Pengajuan berhasil dikirim! Status saat ini: **Menunggu Verifikasi Admin Desa**.")

    # --- TAB 2: CEK STATUS & EDIT MANDIRI ---
    with tab_cek:
        q = st.text_input("Masukkan 16 digit NIK atau No. KK", placeholder="Contoh: 1106073001920002")
        st.caption("Contoh uji coba Edit Mandiri (status Menunggu): `1106073001920002` (Abdul Halim, 4 digit akhir HP: `4433`)")

        if q.strip():
            found = next((w for w in db["warga"] if w["nik"] == q.strip() or w["kk"] == q.strip()), None)
            if not found:
                st.error(f"Data dengan NIK / No. KK `{q.strip()}` tidak ditemukan.")
            else:
                _, _, _, df_rank, _ = compute_saw()
                st.markdown(f"### {found['nama']}")
                st.write(f"- **NIK / No. KK:** `{found['nik']}` / `{found['kk']}`")
                st.write(f"- **Dusun:** {found['dusun']} | **Desil:** Desil {found['c1']} | **No. HP:** `{found['hp']}` | **Email:** `{found.get('email', '-')}`")
                st.write(f"- **Status Verifikasi:** `{found['status']}`")

                if found["status"] == "Terverifikasi" and not df_rank.empty:
                    rrow = df_rank[df_rank["id"] == found["id"]]
                    if not rrow.empty:
                        rk = int(rrow.iloc[0]["Rank"])
                        sc = float(rrow.iloc[0]["Skor Akhir (V)"])
                        kl = str(rrow.iloc[0]["Status Kelayakan"])
                        st.info(f"Peringkat {'FINAL' if db.get('is_final') else 'sementara'}: **#{rk}** • Skor SAW: **{sc:.4f}** • Status: **{kl}**")

                if found["status"] == "Menunggu":
                    if closed:
                        st.error("Edit mandiri sudah ditutup karena batas terakhir pendaftaran berakhir atau data sudah final.")
                    else:
                        st.markdown("#### ✏️ Ada Salah Isi? Edit Mandiri")
                        last4 = st.text_input("Verifikasi 4 digit terakhir No. HP", max_chars=4, key="verify_last4_input")
                        if st.button("Perbaiki Data", type="primary"):
                            if last4.strip() == str(found["hp"])[-4:]:
                                st.session_state.editing_warga_id = found["id"]
                                st.success("Verifikasi berhasil! Silakan pindah ke tab **Form Pengajuan Mandiri** untuk mengedit.")
                            else:
                                st.error("4 digit terakhir No. HP tidak cocok.")


# ============================================================
# DASHBOARD & MENU ADMIN DESA
# ============================================================
def page_admin():
    with st.sidebar:
        st.markdown("### 🏛️ SPK BLT Desa Laayon")
        st.caption("Metode SAW • Panel Admin")
        menu = st.radio(
            "Navigasi",
            ["Dashboard", "Data Kriteria", "Data Alternatif", "Perhitungan SAW", "Hasil Perangkingan"],
            label_visibility="collapsed",
        )
        total_bobot = sum(float(k["bobot"]) for k in db["kriteria"])
        if abs(total_bobot - 1.0) < 0.001:
            st.success(f"Bobot: {total_bobot * 100:.0f}% (Valid)")
        else:
            st.error(f"Bobot: {total_bobot * 100:.0f}% (Wajib 100%)")

        pending_cnt = sum(1 for w in db["warga"] if w["status"] == "Menunggu")
        if pending_cnt > 0:
            st.warning(f"{pending_cnt} warga menunggu verifikasi")

        st.divider()
        if st.button("👥 Lihat Portal Warga", use_container_width=True):
            st.session_state.admin_preview = True
            st.session_state.role = "warga"
            st.rerun()
        if st.button("🚪 Logout Admin", use_container_width=True):
            st.session_state.admin_preview = False
            st.session_state.role = None
            st.rerun()

    df_x, df_r, df_v, df_rank, meta = compute_saw()

    # 1. DASHBOARD
    if menu == "Dashboard":
        st.title("Dashboard Ringkasan")
        st.caption("Sistem Pendukung Keputusan BLT Desa Laayon (Metode SAW)")

        layak = int((df_rank["Status Kelayakan"] == "Layak").sum()) if not df_rank.empty else 0
        cad = int((df_rank["Status Kelayakan"] == "Cadangan").sum()) if not df_rank.empty else 0
        pending = sum(1 for w in db["warga"] if w["status"] == "Menunggu")
        total_bobot = sum(float(k["bobot"]) for k in db["kriteria"])

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(f'<div class="kpi-card"><div class="kpi-label">Total Warga Terdata</div><div class="kpi-val">{len(db["warga"])} KK</div><div class="kpi-sub">{len(df_rank)} terverifikasi • {pending} menunggu</div></div>', unsafe_allow_html=True)
        c2.markdown(f'<div class="kpi-card"><div class="kpi-label">Kuota Penerima BLT</div><div class="kpi-val">{db["kuota"]} KK</div><div class="kpi-sub">{layak} Layak • {cad} Cadangan</div></div>', unsafe_allow_html=True)
        c3.markdown(f'<div class="kpi-card"><div class="kpi-label">Batas Daftar</div><div class="kpi-val" style="font-size:1.05rem; margin-top:0.55rem;">{format_deadline_label(db.get("deadline",""))}</div><div class="kpi-sub">{"Ditutup" if is_registration_closed() else "Dibuka"}</div></div>', unsafe_allow_html=True)
        c4.markdown(f'<div class="kpi-card"><div class="kpi-label">Total Bobot SAW</div><div class="kpi-val">{total_bobot*100:.0f}%</div><div class="kpi-sub">{"Valid (1.00)" if abs(total_bobot-1)<0.001 else "Belum 100%"}</div></div>', unsafe_allow_html=True)

        st.markdown("### ")
        col_g1, col_g2 = st.columns([2, 1])
        with col_g1:
            st.subheader("Distribusi Skor Akhir (Top 10)")
            if not df_rank.empty:
                chart_df = df_rank.head(10).set_index("Nama")[["Skor Akhir (V)"]]
                st.bar_chart(chart_df, color="#0F766E")
        with col_g2:
            st.subheader("Ringkasan per Dusun")
            dusun_df = pd.DataFrame(db["warga"])["dusun"].value_counts().rename_axis("Dusun").reset_index(name="Jumlah KK")
            st.dataframe(dusun_df, use_container_width=True, hide_index=True)

        st.subheader("Top 5 Ranking Teratas")
        if not df_rank.empty:
            st.dataframe(df_rank.drop(columns=["id"]).head(5), use_container_width=True, hide_index=True)

    # 2. DATA KRITERIA
    elif menu == "Data Kriteria":
        st.title("Data Kriteria & Bobot")
        total_bobot = sum(float(k["bobot"]) for k in db["kriteria"])
        st.progress(min(total_bobot, 1.0), text=f"Total Bobot Saat Ini: {total_bobot * 100:.0f}% ({total_bobot:.2f} / 1.00)")

        col_t, col_f = st.columns([1.6, 1])
        with col_t:
            st.dataframe(pd.DataFrame(db["kriteria"]), use_container_width=True, hide_index=True)
        with col_f:
            st.subheader("Edit Bobot & Atribut")
            locked = db.get("is_final", False)
            kode_pilih = st.selectbox("Pilih Kode Kriteria", [k["kode"] for k in db["kriteria"]], disabled=locked)
            target = next(k for k in db["kriteria"] if k["kode"] == kode_pilih)
            with st.form("edit_kriteria_form"):
                nama_baru = st.text_input("Nama Kriteria", value=target["nama"], disabled=locked)
                atribut_baru = st.radio("Atribut", ["Benefit", "Cost"], index=0 if target["atribut"] == "Benefit" else 1, horizontal=True, disabled=locked)
                bobot_baru = st.number_input("Bobot (0.00 – 1.00)", min_value=0.0, max_value=1.0, step=0.05, value=float(target["bobot"]), disabled=locked)
                if st.form_submit_button("Simpan Perubahan", type="primary", disabled=locked, use_container_width=True):
                    target["nama"] = nama_baru.strip()
                    target["atribut"] = atribut_baru
                    target["bobot"] = round(float(bobot_baru), 4)
                    save_db(db)
                    st.success(f"Kriteria {kode_pilih} berhasil diperbarui.")
                    st.rerun()
            if st.button("Reset Bobot Default (100%)", disabled=locked, use_container_width=True):
                db["kriteria"] = [dict(k) for k in DEFAULT_KRITERIA]
                save_db(db)
                st.rerun()

    # 3. DATA ALTERNATIF, VERIFIKASI & BATAS TERAKHIR DAFTAR
    elif menu == "Data Alternatif":
        st.title("Data Alternatif & Verifikasi Warga")
        locked = db.get("is_final", False)

        # Kontrol Batas Terakhir Daftar
        with st.expander("🗓️ Atur Batas Terakhir Pendaftaran Warga", expanded=True):
            dl_dt = datetime.fromisoformat(db["deadline"]) if db.get("deadline") else datetime.now() + timedelta(days=7)
            col_d1, col_d2, col_d3 = st.columns([1.2, 1.2, 1])
            with col_d1:
                new_date = st.date_input("Tanggal Batas Akhir", value=dl_dt.date())
            with col_d2:
                new_time = st.time_input("Jam Batas Akhir", value=dl_dt.time())
            with col_d3:
                st.write("")
                st.write("")
                if st.button("Simpan Batas Daftar", type="primary", use_container_width=True):
                    combined = datetime.combine(new_date, new_time)
                    db["deadline"] = combined.strftime("%Y-%m-%dT%H:%M")
                    save_db(db)
                    st.success(f"Batas terakhir daftar diperbarui: {format_deadline_label(db['deadline'])}")
                    st.rerun()

        # Filter
        f1, f2, f3 = st.columns([2, 1, 1])
        search_q = f1.text_input("Cari NIK / No. KK / Nama / No. HP")
        filter_dusun = f2.selectbox("Filter Dusun", ["Semua"] + DUSUN_LIST)
        filter_desil = f3.selectbox("Filter Desil", ["Semua"] + [f"Desil {i}" for i in range(1, 11)])

        rows = []
        for w in db["warga"]:
            if search_q.strip():
                sq = search_q.strip().lower()
                if sq not in w["nama"].lower() and sq not in w["nik"] and sq not in w["kk"] and sq not in w["hp"] and sq not in w.get("email", "").lower():
                    continue
            if filter_dusun != "Semua" and w["dusun"] != filter_dusun:
                continue
            if filter_desil != "Semua" and f"Desil {w['c1']}" != filter_desil:
                continue
            rows.append(w)

        if rows:
            df_show = pd.DataFrame(
                [
                    {
                        "ID": w["id"],
                        "NIK": w["nik"],
                        "No. KK": w["kk"],
                        "Nama": w["nama"],
                        "No. HP / WA": w["hp"],
                        "Email": w.get("email", "-"),
                        "Dusun": w["dusun"],
                        "Desil": f"Desil {w['c1']}",
                        "Tanggungan": w["c3"],
                        "Disabilitas": f"{w['c5']} ({w.get('dis_desc','Tidak ada')})",
                        "Aset (Rp)": f"Rp{int(w['c6']):,}".replace(",", "."),
                        "Sumber": w["sumber"],
                        "Status": w["status"],
                    }
                    for w in rows
                ]
            )
            st.dataframe(df_show, use_container_width=True, hide_index=True)

            # Aksi Cepat Verifikasi / Hapus
            st.subheader("Aksi Verifikasi / Kelola Data")
            act_c1, act_c2, act_c3 = st.columns([2, 1, 1])
            pilih_id = act_c1.selectbox(
                "Pilih Warga",
                [w["id"] for w in rows],
                format_func=lambda i: next((f"{w['nama']} — {w['dusun']} ({w['status']})" for w in rows if w["id"] == i), str(i)),
            )
            selected_w = next(w for w in db["warga"] if w["id"] == pilih_id)
            wa_num = re.sub(r"^0", "62", selected_w["hp"])
            act_c1.markdown(f"[📲 Hubungi via WhatsApp ({selected_w['hp']})](https://wa.me/{wa_num})")
            if act_c2.button("✅ Verifikasi Warga", disabled=locked or selected_w["status"] == "Terverifikasi", use_container_width=True):
                selected_w["status"] = "Terverifikasi"
                save_db(db)
                st.success(f"{selected_w['nama']} berhasil diverifikasi.")
                st.rerun()
            if act_c3.button("🗑️ Hapus Data", disabled=locked, use_container_width=True):
                db["warga"] = [w for w in db["warga"] if w["id"] != pilih_id]
                save_db(db)
                st.warning(f"Data {selected_w['nama']} telah dihapus.")
                st.rerun()
        else:
            st.info("Tidak ada data warga yang cocok dengan filter.")

        # Form Tambah Warga oleh Admin
        with st.expander("➕ Tambah Warga Baru (Input Admin)"):
            inject_rupiah_formatter()
            with st.form("admin_add_warga"):
                a1, a2 = st.columns(2)
                an = a1.text_input("NIK (16 digit)")
                ak = a2.text_input("No. KK (16 digit)")
                anama = a1.text_input("Nama Kepala Keluarga")
                ahp = a2.text_input("No. HP / WA (08...)")
                aemail = a1.text_input("Email Warga (contoh: nama@gmail.com)")
                adusun = a1.selectbox("Dusun", DUSUN_LIST)
                astatus = a2.selectbox("Status Verifikasi", ["Terverifikasi", "Menunggu"])
                ac1 = a1.selectbox("Desil (1–10)", list(range(1, 11)))
                ac2 = a2.selectbox("Penghasilan", list(PENGHASILAN_LABELS.keys()), format_func=lambda x: PENGHASILAN_LABELS[x])
                ac3 = a1.number_input("Jumlah Tanggungan (Orang)", min_value=0, max_value=20, value=0)
                ac4 = a2.selectbox("Kelayakan Rumah", list(RUMAH_LABELS.keys()), format_func=lambda x: RUMAH_LABELS[x])
                ac5 = a1.number_input("Jumlah Disabilitas (Orang)", min_value=0, max_value=10, value=0)
                adis_desc = a2.text_input("Keterangan Disabilitas", value="")
                ac6_raw = a1.text_input("Perkiraan Nilai Aset (Rp)", value="0", placeholder="Contoh: 1,500,000")
                aaset_desc = a2.text_input("Deskripsi Aset", value="")
                if st.form_submit_button("Simpan Warga", type="primary", disabled=locked):
                    if not valid_nik_kk(an) or not valid_nik_kk(ak) or not anama.strip() or not valid_hp(ahp) or not valid_email(aemail):
                        st.error("Periksa kembali NIK (16 digit), No. KK (16 digit), Nama, No. HP (08...), dan Email yang valid.")
                    else:
                        db["warga"].insert(
                            0,
                            {
                                "id": db["next_id"],
                                "nik": an.strip(),
                                "kk": ak.strip(),
                                "nama": anama.strip(),
                                "hp": ahp.strip(),
                                "email": aemail.strip().lower(),
                                "dusun": adusun,
                                "sumber": "Admin",
                                "status": astatus,
                                "c1": int(ac1),
                                "c2": int(ac2),
                                "c3": int(ac3),
                                "c4": int(ac4),
                                "c5": int(ac5),
                                "dis_desc": adis_desc.strip() if int(ac5) > 0 and adis_desc.strip() else ("Ada" if int(ac5) > 0 else "Tidak ada"),
                                "c6": parse_rupiah(ac6_raw),
                                "aset_desc": aaset_desc.strip() or "Tidak ada",
                            },
                        )
                        db["next_id"] += 1
                        save_db(db)
                        st.success("Data warga berhasil ditambahkan.")
                        st.rerun()

    # 4. PERHITUNGAN SAW
    elif menu == "Perhitungan SAW":
        st.title("Proses Perhitungan SAW")
        st.info("Rumus: **Benefit** `r = x / max(x)`  |  **Cost** `r = min(x) / x`  |  **Skor Akhir** `V = Σ (w × r)`")
        if df_x.empty:
            st.warning("Belum ada data warga berstatus Terverifikasi.")
        else:
            t1, t2, t3 = st.tabs(["1. Matriks Keputusan (X)", "2. Matriks Normalisasi (R)", "3. Perkalian Bobot & Skor (V)"])
            with t1:
                st.dataframe(df_x, use_container_width=True, hide_index=True)
            with t2:
                st.dataframe(df_r, use_container_width=True, hide_index=True)
                st.caption("Bobot kriteria (w): " + " | ".join([f"{k['kode']}={k['bobot']:.2f}" for k in db["kriteria"]]))
            with t3:
                st.dataframe(df_v, use_container_width=True, hide_index=True)

    # 5. HASIL PERANGKINGAN, BACKUP & EXCEL FINAL
    elif menu == "Hasil Perangkingan":
        st.title("Hasil Perangkingan & Laporan Final")
        max_q = max(len(df_rank), 1)
        kuota_baru = st.slider("Kuota Penerima BLT (KK)", min_value=1, max_value=max_q, value=min(int(db["kuota"]), max_q), disabled=db.get("is_final", False))
        if kuota_baru != db["kuota"]:
            db["kuota"] = kuota_baru
            save_db(db)
            st.rerun()

        c_a, c_b, c_c, c_d = st.columns(4)
        layak_n = int((df_rank["Status Kelayakan"] == "Layak").sum()) if not df_rank.empty else 0
        cad_n = int((df_rank["Status Kelayakan"] == "Cadangan").sum()) if not df_rank.empty else 0
        tidak_n = int((df_rank["Status Kelayakan"] == "Tidak Layak").sum()) if not df_rank.empty else 0
        c_a.metric("Layak", f"{layak_n} KK")
        c_b.metric("Cadangan", f"{cad_n} KK")
        c_c.metric("Tidak Layak", f"{tidak_n} KK")
        with c_d:
            st.write("")
            if db.get("is_final"):
                if st.button("🔓 Buka Kunci Final", use_container_width=True):
                    db["is_final"] = False
                    save_db(db)
                    st.rerun()
            else:
                if st.button("🔒 Finalisasi Admin", type="primary", use_container_width=True):
                    db["is_final"] = True
                    save_db(db)
                    st.success("Data dikunci & difinalisasi! Siap unduh Excel Final.")
                    st.rerun()

        # Backup JSON & Export Excel Final
        st.divider()
        b1, b2, b3 = st.columns(3)
        with b1:
            json_bytes = json.dumps(db, ensure_ascii=False, indent=2).encode("utf-8")
            st.download_button(
                "💾 Backup Data (JSON)",
                data=json_bytes,
                file_name=f"backup_blt_desa_laayon_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json",
                use_container_width=True,
            )
        with b2:
            excel_bytes = generate_excel_bytes()
            status_tag = "FINAL" if db.get("is_final") else "DRAFT"
            st.download_button(
                f"📥 Unduh Excel {status_tag} (.xlsx)",
                data=excel_bytes,
                file_name=f"Laporan_BLT_Desa_Laayon_{status_tag}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
            )
        with b3:
            uploaded = st.file_uploader("Restore Backup JSON", type=["json"], label_visibility="collapsed")
            if uploaded is not None:
                try:
                    restored = json.loads(uploaded.read().decode("utf-8"))
                    if "warga" in restored and "kriteria" in restored:
                        st.session_state.db = restored
                        save_db(restored)
                        st.success("Restore backup JSON berhasil!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Gagal membaca JSON: {e}")

        if not df_rank.empty:
            st.dataframe(df_rank.drop(columns=["id"]), use_container_width=True, hide_index=True)


# ============================================================
# ROUTER UTAMA
# ============================================================
if st.session_state.role is None:
    page_login()
elif st.session_state.role == "warga":
    page_portal_warga()
else:
    page_admin()
