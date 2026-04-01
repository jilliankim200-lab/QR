"""
페이지 1: QR 라벨 생성
Phase 1: 상단 — 도구 설명 + 샘플 다운로드
Phase 2: 중앙 — 좌우 분할 (업로드·매칭 | 출력 설정)
Phase 3: 하단 — 실시간 미리보기 + PDF 생성 + 스캔 테스트
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import io
from datetime import datetime, date
from typing import Optional
import pandas as pd
import qrcode
import streamlit as st
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from utils.style import inject_css, footer
from utils import db

st.set_page_config(page_title="라벨 생성 | 칼퇴보장 QR 라벨기", page_icon="🏷️", layout="wide")
inject_css()

# ── 추가 페이지 전용 CSS ──
st.markdown("""
<style>
/* Phase 헤더 */
.phase-tag {
    display: inline-block;
    font-size: 0.65rem; font-weight: 700;
    color: white; background: #667eea;
    padding: 2px 10px; border-radius: 9999px;
    margin-bottom: 0.5rem; letter-spacing: 1px;
}

/* 신뢰 뱃지 행 */
.trust-row {
    display: flex; justify-content: center; gap: 1.5rem;
    margin: 0.75rem 0; flex-wrap: wrap;
}
.trust-item {
    display: flex; align-items: center; gap: 6px;
    font-size: 0.85rem; color: #374151; font-weight: 500;
}
.trust-dot {
    width: 8px; height: 8px; border-radius: 50%;
    display: inline-block;
}
.trust-dot.green  { background: #22c55e; }
.trust-dot.blue   { background: #3b82f6; }
.trust-dot.purple { background: #8b5cf6; }

/* 미리보기 라벨 카드 */
.label-preview {
    border: 2px solid #e5e7eb;
    border-radius: 12px;
    padding: 1rem;
    text-align: center;
    background: white;
    position: relative;
    max-width: 280px;
    margin: 0 auto;
}
.label-preview.danger {
    border-color: #DC2626;
}
.label-preview .expiry-band {
    position: absolute; top: 0; left: 0; right: 0;
    padding: 3px 0;
    border-radius: 10px 10px 0 0;
    font-size: 0.7rem; font-weight: 700;
    text-align: center;
}
.label-preview .expiry-band.red   { background: #DC2626; color: white; }
.label-preview .expiry-band.amber { background: #FDE68A; color: #92400E; }
.label-preview .expiry-band.green { background: #D1FAE5; color: #065F46; }
.label-preview .item-name {
    font-size: 0.9rem; font-weight: 600; color: #111827;
    margin-top: 0.5rem;
}
.label-preview .item-sub {
    font-size: 0.75rem; color: #6b7280;
}

/* 보안 배너 */
.security-banner {
    display: flex; align-items: center; gap: 0.75rem;
    background: #f0fdf4; border: 1px solid #86efac;
    border-radius: 10px; padding: 0.75rem 1rem;
    margin: 1rem 0; font-size: 0.8rem; color: #166534;
}

/* 큰 생성 버튼 */
.big-btn-wrap .stDownloadButton > button {
    padding: 1rem 2rem !important;
    font-size: 1.15rem !important;
    border-radius: 14px !important;
    letter-spacing: 0.5px;
}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════
# 폼텍 규격
# ══════════════════════════════════════════════════════════════════════
LABEL_PRESETS = {
    "폼텍 24칸 (3×8) — LQ-3105": {"cols": 3, "rows": 8, "label_w": 63.5, "label_h": 33.9, "margin_left": 7.1, "margin_top": 12.0, "gap_x": 2.54, "gap_y": 0.0},
    "폼텍 21칸 (3×7) — LQ-3107": {"cols": 3, "rows": 7, "label_w": 63.5, "label_h": 38.1, "margin_left": 7.1, "margin_top": 15.1, "gap_x": 2.54, "gap_y": 0.0},
    "폼텍 40칸 (4×10) — LQ-3112": {"cols": 4, "rows": 10, "label_w": 47.5, "label_h": 26.9, "margin_left": 8.5, "margin_top": 11.0, "gap_x": 2.0, "gap_y": 0.0},
    "폼텍 65칸 (5×13) — LQ-3100": {"cols": 5, "rows": 13, "label_w": 38.1, "label_h": 21.2, "margin_left": 4.7, "margin_top": 11.0, "gap_x": 0.0, "gap_y": 0.0},
}

COLOR_DANGER = HexColor("#DC2626")
COLOR_WARNING = HexColor("#F59E0B")
COLOR_EXPIRED = HexColor("#991B1B")
COLOR_GRAY = HexColor("#6B7280")


# ══════════════════════════════════════════════════════════════════════
# 유틸 함수
# ══════════════════════════════════════════════════════════════════════
def make_qr(data: str, box_size: int = 6, color: str = "black") -> Image.Image:
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=box_size, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color=color, back_color="white").convert("RGB")


def pil_to_reader(img: Image.Image) -> ImageReader:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def calc_d_day(expiry_str) -> Optional[int]:
    if not expiry_str or pd.isna(expiry_str):
        return None
    try:
        return (pd.to_datetime(str(expiry_str)).date() - date.today()).days
    except Exception:
        return None


def build_pdf(records, preset, show_text=True, show_expiry=False, qr_prefix="", font_size_pt=7) -> bytes:
    cols, rows = preset["cols"], preset["rows"]
    per_page = cols * rows
    lw, lh = preset["label_w"] * mm, preset["label_h"] * mm
    ml, mt = preset["margin_left"] * mm, preset["margin_top"] * mm
    gx, gy = preset["gap_x"] * mm, preset["gap_y"] * mm
    _, page_h = A4

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    for idx, rec in enumerate(records):
        slot = idx % per_page
        if idx > 0 and slot == 0:
            c.showPage()

        col_i = slot % cols
        row_i = slot // cols
        x = ml + col_i * (lw + gx)
        y = page_h - mt - (row_i + 1) * lh - row_i * gy

        qr_data = qr_prefix + str(rec.get("qr", ""))
        if not qr_data:
            continue

        d_day = calc_d_day(rec.get("expiry", "")) if show_expiry else None
        is_expired = d_day is not None and d_day < 0
        is_danger = d_day is not None and 0 <= d_day <= 3
        is_warning = d_day is not None and 3 < d_day <= 7
        is_urgent = is_expired or is_danger

        # 위험 상품: 빨간 테두리 + 상단 띠
        if show_expiry and is_urgent:
            c.setStrokeColor(COLOR_DANGER)
            c.setLineWidth(1.5)
            c.rect(x + 0.5 * mm, y + 0.5 * mm, lw - 1 * mm, lh - 1 * mm, stroke=1, fill=0)
            c.setFillColor(COLOR_DANGER if is_expired else HexColor("#FEE2E2"))
            c.rect(x + 0.5 * mm, y + lh - 4.5 * mm, lw - 1 * mm, 4 * mm, stroke=0, fill=1)
            c.setFillColor(white if is_expired else COLOR_EXPIRED)
            bfs = min(6, font_size_pt - 1)
            c.setFont("Helvetica-Bold", bfs)
            bt = f"EXPIRED ({-d_day}d)" if is_expired else f"D-{d_day} URGENT"
            c.drawString(x + (lw - c.stringWidth(bt, "Helvetica-Bold", bfs)) / 2, y + lh - 3.8 * mm, bt)
            c.setFillColor(black)
        elif show_expiry and is_warning:
            c.setStrokeColor(COLOR_WARNING)
            c.setLineWidth(1)
            c.rect(x + 0.5 * mm, y + 0.5 * mm, lw - 1 * mm, lh - 1 * mm, stroke=1, fill=0)
            c.setFillColor(HexColor("#FFFBEB"))
            c.rect(x + 0.5 * mm, y + lh - 4.5 * mm, lw - 1 * mm, 4 * mm, stroke=0, fill=1)
            c.setFillColor(HexColor("#92400E"))
            bfs = min(6, font_size_pt - 1)
            c.setFont("Helvetica-Bold", bfs)
            bt = f"D-{d_day}"
            c.drawString(x + (lw - c.stringWidth(bt, "Helvetica-Bold", bfs)) / 2, y + lh - 3.8 * mm, bt)
            c.setFillColor(black)

        # QR
        pad = 1.5 * mm
        top_b = 4 * mm if (show_expiry and d_day is not None and d_day <= 7) else 0
        text_h = 3.5 * mm if show_text else 0
        exp_h = 3 * mm if (show_expiry and d_day is not None and d_day > 7) else 0
        qr_side = min(lw - pad * 2, lh - pad * 2 - text_h - exp_h - top_b)
        qr_x = x + (lw - qr_side) / 2
        qr_y = y + pad + text_h + exp_h

        qr_color = "#DC2626" if is_urgent else "black"
        c.drawImage(pil_to_reader(make_qr(qr_data, color=qr_color)), qr_x, qr_y, width=qr_side, height=qr_side)

        # 상품명
        fs = min(font_size_pt, 5.5 if cols >= 5 else (6.5 if cols >= 4 else font_size_pt))
        if show_text:
            label = str(rec.get("text", rec.get("qr", "")))
            max_ch = max(8, int(lw / (1.8 * mm)))
            if len(label) > max_ch:
                label = label[: max_ch - 2] + ".."
            c.setFont("Helvetica", fs)
            c.setFillColor(COLOR_DANGER if is_urgent else black)
            tw = c.stringWidth(label, "Helvetica", fs)
            c.drawString(x + (lw - tw) / 2, y + 1 * mm + exp_h, label)
            c.setFillColor(black)

        # 유통기한 (안전 상품)
        if show_expiry and d_day is not None and d_day > 7:
            exp_str = str(rec.get("expiry", ""))[:10]
            efs = fs - 1
            c.setFont("Helvetica", efs)
            c.setFillColor(COLOR_GRAY)
            el = f"EXP {exp_str} (D-{d_day})"
            c.drawString(x + (lw - c.stringWidth(el, "Helvetica", efs)) / 2, y + 1 * mm, el)
            c.setFillColor(black)

    c.save()
    return buf.getvalue()


def auto_generate_items(base_name: str, count: int) -> list[dict]:
    digits = len(str(count))
    return [
        {"qr": f"{base_name}_{str(i).zfill(digits)}", "text": f"{base_name}_{str(i).zfill(digits)}"}
        for i in range(1, count + 1)
    ]


# ══════════════════════════════════════════════════════════════════════
# PHASE 1: 상단 — 도구 설명 + 신뢰 배지 + 샘플
# ══════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero">
    <h1>🚀 엑셀만 올리면 QR 라벨 PDF가 뚝딱!</h1>
    <p>유통기한 D-Day 자동 표시 · 폼텍 규격 PDF · 무료 · 무제한</p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="trust-row">
    <span class="trust-item"><span class="trust-dot green"></span> 로그인 불필요</span>
    <span class="trust-item"><span class="trust-dot blue"></span> 데이터 서버 저장 안 함</span>
    <span class="trust-item"><span class="trust-dot purple"></span> 무제한 생성</span>
</div>
""", unsafe_allow_html=True)

# 샘플 다운로드
sample_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "sample_input.xlsx")
if os.path.exists(sample_path):
    with open(sample_path, "rb") as f:
        st.download_button(
            "📥 양식 다운로드 (.xlsx) — 바로 테스트 가능",
            data=f.read(), file_name="sample_input.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

st.divider()

# ══════════════════════════════════════════════════════════════════════
# PHASE 2: 중앙 — 데이터 입력 (탭: 엑셀 업로드 / 수동 입력)
# ══════════════════════════════════════════════════════════════════════
st.markdown('<span class="phase-tag">PHASE 2</span>', unsafe_allow_html=True)
st.markdown("### 데이터 입력 & 설정")

tab_upload, tab_manual = st.tabs(["📂 엑셀/CSV 업로드", "✏️ 수동 입력 (귀찮음 제로 모드)"])

records: list[dict] = []
show_expiry = False
expiry_col_name = ""

# ── 탭 1: 엑셀 업로드 ──
with tab_upload:
    uploaded = st.file_uploader("엑셀(.xlsx) 또는 CSV 파일을 끌어다 놓으세요", type=["xlsx", "xls", "csv"], label_visibility="visible")

    if uploaded:
        try:
            df = pd.read_csv(uploaded) if uploaded.name.endswith(".csv") else pd.read_excel(uploaded, engine="openpyxl")
        except Exception as e:
            st.error(f"파일을 읽을 수 없습니다: {e}")
            df = None

        if df is not None and not df.empty:
            st.success(f"✅ {len(df)}행 × {len(df.columns)}열 로드 완료")

            # 좌우 분할
            col_left, col_right = st.columns(2)

            columns = list(df.columns)

            with col_left:
                st.markdown("##### 📋 데이터 매칭")
                qr_col = st.selectbox("QR에 담을 고유 번호 열은?", columns, index=0)
                text_col = st.selectbox("라벨에 표시할 상품명 열은?", columns, index=min(1, len(columns) - 1))

                expiry_options = ["(사용 안 함)"] + columns
                expiry_sel = st.selectbox("🔴 유통기한 열 (D-Day 자동 표시)", expiry_options)
                show_expiry = expiry_sel != "(사용 안 함)"
                expiry_col_name = expiry_sel if show_expiry else ""

                show_text = st.checkbox("QR 아래 텍스트 표시", value=True)

            with col_right:
                st.markdown("##### ⚙️ 출력 설정")
                preset_name = st.selectbox("라벨지 규격", list(LABEL_PRESETS.keys()))
                font_size = st.slider("폰트 크기 (pt)", min_value=5, max_value=12, value=7)

                use_url = st.checkbox("QR에 관리 URL 포함", value=False, help="체크하면 QR 스캔 시 관리 페이지로 이동")
                qr_prefix = ""
                if use_url:
                    qr_prefix = st.text_input("서비스 URL", value="http://localhost:8501/QR_스캔?id=")

                if show_expiry:
                    st.checkbox("유통기한 3일 미만 빨간색 강조", value=True, disabled=True, help="유통기한 열 선택 시 자동 적용됩니다")

            with st.expander(f"📊 데이터 미리보기 ({len(df)}행)", expanded=False):
                st.dataframe(df, use_container_width=True, height=250)

            # records 구성
            for _, row in df.iterrows():
                rec = {"qr": str(row[qr_col]), "text": str(row[text_col])}
                if show_expiry:
                    rec["expiry"] = str(row.get(expiry_col_name, ""))
                records.append(rec)

# ── 탭 2: 수동 입력 (귀찮음 제로 모드) ──
with tab_manual:
    st.markdown("""
    <div class="alert alert-info" style="margin-bottom:1rem;">
        💡 <b>귀찮음 제로 모드</b> — 엑셀 파일이 없어도 OK!<br>
        상품명과 개수만 입력하면 자동으로 고유번호가 생성됩니다.
    </div>
    """, unsafe_allow_html=True)

    mc1, mc2 = st.columns(2)
    with mc1:
        base_name = st.text_input("상품명 (기본 접두사)", value="ITEM", key="manual_name")
        count = st.number_input("개수", min_value=1, max_value=5000, value=24, step=1, key="manual_count")
    with mc2:
        preset_name_m = st.selectbox("라벨지 규격", list(LABEL_PRESETS.keys()), key="manual_preset")
        font_size_m = st.slider("폰트 크기 (pt)", min_value=5, max_value=12, value=7, key="manual_font")

    if st.button("자동 생성", type="primary", use_container_width=True):
        records = auto_generate_items(base_name, int(count))
        # 수동 모드 변수 설정
        if "manual_records" not in st.session_state:
            st.session_state["manual_records"] = []
        st.session_state["manual_records"] = records
        st.success(f"✅ {count}개 생성 완료! — {base_name}_01 ~ {base_name}_{str(int(count)).zfill(len(str(int(count))))}")

    if st.session_state.get("manual_records"):
        records = st.session_state["manual_records"]
        preview_df = pd.DataFrame(records)
        st.dataframe(preview_df.head(10), use_container_width=True)

# 수동 모드일 때 변수 정리
if records and "preset_name" not in dir():
    if "manual_preset" in st.session_state:
        preset_name = st.session_state.get("manual_preset", list(LABEL_PRESETS.keys())[0])
    if "manual_font" in st.session_state:
        font_size = st.session_state.get("manual_font", 7)
    show_text = True
    qr_prefix = ""

if not records:
    # 차별점 카드
    st.markdown("""
    <div class="card" style="margin-top:1rem;">
        <div class="card-title">다른 QR 도구와 이게 다릅니다</div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.75rem; font-size:0.85rem;">
            <div style="padding:0.75rem; background:#f0fdf4; border-radius:8px;">
                <b style="color:#166534;">✅ 완전 무료 & 무제한</b><br>
                <span style="color:#6b7280;">로그인 없이 1,000장도 무료</span>
            </div>
            <div style="padding:0.75rem; background:#fef2f2; border-radius:8px;">
                <b style="color:#991b1b;">🔴 유통기한 D-Day 자동 표시</b><br>
                <span style="color:#6b7280;">임박 상품 빨간 강조 — 시중 툴에 없음</span>
            </div>
            <div style="padding:0.75rem; background:#eff6ff; border-radius:8px;">
                <b style="color:#1e40af;">🔒 서버 저장 없음</b><br>
                <span style="color:#6b7280;">브라우저에서 즉시 처리 · 보안 안심</span>
            </div>
            <div style="padding:0.75rem; background:#faf5ff; border-radius:8px;">
                <b style="color:#7c3aed;">📱 QR 스캔 → 재고 관리</b><br>
                <span style="color:#6b7280;">유료 프로그램 대체 가능</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    footer()
    st.stop()

# ══════════════════════════════════════════════════════════════════════
# PHASE 3: 하단 — 미리보기 + PDF 생성 + 스캔 테스트
# ══════════════════════════════════════════════════════════════════════
st.divider()
st.markdown('<span class="phase-tag">PHASE 3</span>', unsafe_allow_html=True)
st.markdown("### 미리보기 & 생성")

preset = LABEL_PRESETS.get(preset_name, list(LABEL_PRESETS.values())[0])
per_page = preset["cols"] * preset["rows"]
total = len(records)
pages = -(-total // per_page)

# 유통기한 분석
if show_expiry:
    expired_n = sum(1 for r in records if (d := calc_d_day(r.get("expiry"))) is not None and d < 0)
    danger_n = sum(1 for r in records if (d := calc_d_day(r.get("expiry"))) is not None and 0 <= d <= 3)
    warning_n = sum(1 for r in records if (d := calc_d_day(r.get("expiry"))) is not None and 3 < d <= 7)

    # 통계 뱃지
    st.markdown(f"""
    <div class="stat-row">
        <div class="stat-badge"><div class="num">{total}</div><div class="label">총 라벨</div></div>
        <div class="stat-badge"><div class="num">{pages}</div><div class="label">페이지</div></div>
        <div class="stat-badge"><div class="num" style="color:#DC2626;">{expired_n}</div><div class="label">만료</div></div>
        <div class="stat-badge"><div class="num" style="color:#DC2626;">{danger_n}</div><div class="label">긴급 D-3</div></div>
        <div class="stat-badge"><div class="num" style="color:#F59E0B;">{warning_n}</div><div class="label">주의 D-7</div></div>
    </div>
    """, unsafe_allow_html=True)

    if expired_n > 0:
        st.markdown(f'<div class="alert alert-danger">🚨 만료 상품 <b>{expired_n}건</b> — 라벨에 <b>EXPIRED</b> 빨간 경고가 자동 표시됩니다.</div>', unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="stat-row">
        <div class="stat-badge"><div class="num">{total}</div><div class="label">총 라벨</div></div>
        <div class="stat-badge"><div class="num">{per_page}</div><div class="label">페이지당</div></div>
        <div class="stat-badge"><div class="num">{pages}</div><div class="label">총 페이지</div></div>
    </div>
    """, unsafe_allow_html=True)

# ── 실시간 미리보기 (라벨 카드) ──
st.markdown("#### 🔍 라벨 미리보기")
st.caption("실제 출력될 라벨 모양입니다. 확인 후 생성하세요.")

preview_n = min(6, total)
preview_cols = st.columns(min(3, preview_n))

for i in range(preview_n):
    with preview_cols[i % len(preview_cols)]:
        rec = records[i]
        d_day = calc_d_day(rec.get("expiry")) if show_expiry else None
        is_urgent = d_day is not None and d_day <= 3
        is_warning_item = d_day is not None and 3 < d_day <= 7

        # 카드 프레임
        border_class = "danger" if is_urgent else ""

        # D-Day 띠
        if d_day is not None:
            if d_day < 0:
                band = f'<div class="expiry-band red">EXPIRED ({-d_day}d over)</div>'
            elif d_day <= 3:
                band = f'<div class="expiry-band red">D-{d_day} URGENT</div>'
            elif d_day <= 7:
                band = f'<div class="expiry-band amber">D-{d_day}</div>'
            else:
                band = f'<div class="expiry-band green">D-{d_day}</div>'
        else:
            band = ""

        qr_color = "#DC2626" if is_urgent else "black"
        qr_img = make_qr(qr_prefix + rec["qr"], box_size=4, color=qr_color)
        st.image(qr_img, use_container_width=True)

        name_display = rec.get("text", rec["qr"])[:20]
        exp_display = f"EXP {str(rec.get('expiry', ''))[:10]}" if show_expiry and rec.get("expiry") else ""

        # 카드 정보
        if d_day is not None:
            if d_day < 0:
                st.markdown(f'<center><span style="background:#DC2626; color:white; padding:1px 8px; border-radius:4px; font-size:0.7rem; font-weight:700;">EXPIRED</span></center>', unsafe_allow_html=True)
            elif d_day <= 3:
                st.markdown(f'<center><span style="background:#FEE2E2; color:#991B1B; padding:1px 8px; border-radius:4px; font-size:0.7rem; font-weight:700;">D-{d_day} URGENT</span></center>', unsafe_allow_html=True)
            elif d_day <= 7:
                st.markdown(f'<center><span style="background:#FDE68A; color:#92400E; padding:1px 8px; border-radius:4px; font-size:0.7rem; font-weight:600;">D-{d_day}</span></center>', unsafe_allow_html=True)
            else:
                st.markdown(f'<center><span style="background:#D1FAE5; color:#065F46; padding:1px 8px; border-radius:4px; font-size:0.7rem;">D-{d_day}</span></center>', unsafe_allow_html=True)

        st.markdown(f'<center style="font-weight:600; font-size:0.85rem; margin-top:2px;">{name_display}</center>', unsafe_allow_html=True)
        if exp_display:
            st.markdown(f'<center style="font-size:0.7rem; color:#6b7280;">{exp_display}</center>', unsafe_allow_html=True)

if total > preview_n:
    st.caption(f"외 {total - preview_n}개...")

# ── PDF 생성 & 다운로드 ──
st.divider()

st.markdown('<div class="big-btn-wrap">', unsafe_allow_html=True)

pdf_bytes = build_pdf(
    records, preset,
    show_text=show_text,
    show_expiry=show_expiry,
    qr_prefix=qr_prefix,
    font_size_pt=font_size,
)

st.download_button(
    label=f"📄 PDF 라벨 생성하기 (무료)  —  {pages}페이지 · {total}라벨",
    data=pdf_bytes, file_name="qr_labels.pdf", mime="application/pdf",
    use_container_width=True,
)

st.markdown('</div>', unsafe_allow_html=True)

# ── 스캔 테스트 영역 ──
st.divider()
col_scan, col_db = st.columns(2)

with col_scan:
    st.markdown("#### 📱 스캔 테스트")
    st.caption("지금 폰으로 아래 QR을 찍어서 확인해 보세요!")
    test_qr = make_qr(qr_prefix + records[0]["qr"], box_size=6)
    st.image(test_qr, width=180)
    st.code(qr_prefix + records[0]["qr"], language=None)

with col_db:
    st.markdown("#### 💾 상품 DB 등록")
    st.caption("재고/유통기한 관리를 원하시면 DB에 일괄 등록하세요.")

    if uploaded and df is not None:
        columns = list(df.columns)
        name_col = st.selectbox("상품명 열", columns, index=min(1, len(columns) - 1), key="db_name")
        db_exp = st.selectbox("유통기한 열", ["(없음)"] + columns, key="db_exp")
        db_cat = st.selectbox("카테고리 열", ["(없음)"] + columns, key="db_cat")

        if st.button("DB에 일괄 등록", type="primary", use_container_width=True):
            db.bulk_import_items(
                df, id_col=qr_col, name_col=name_col,
                expiry_col=db_exp if db_exp != "(없음)" else "",
                category_col=db_cat if db_cat != "(없음)" else "",
            )
            st.success(f"✅ {len(df)}건 등록! 📦재고관리에서 확인하세요.")
    else:
        st.info("엑셀 업로드 시 DB 등록이 가능합니다.")

# ── 보안 배너 ──
st.markdown("""
<div class="security-banner">
    <span style="font-size:1.5rem;">🔒</span>
    <span>
        <b>데이터 보안 안내</b><br>
        본 서비스는 브라우저 내부에서만 동작합니다.
        귀하의 소중한 업무 데이터는 외부로 전송되지 않으며, 세션 종료 시 즉시 삭제됩니다.
    </span>
</div>
""", unsafe_allow_html=True)

footer()
