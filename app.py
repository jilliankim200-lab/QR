"""
칼퇴보장 QR 라벨기 — 홈
사이드바 네비게이션의 메인 진입점
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from utils.style import inject_css, hero, footer, stat_badges
from utils import db

st.set_page_config(page_title="QR 라벨기", page_icon="📎", layout="wide")
inject_css()

hero("📎 칼퇴보장 QR 라벨기", "QR 라벨 생성 · 재고 관리 · 유통기한 추적 · 입출고 이력 | 무료 · 무제한")

# ── 현황 요약 ──
items_df = db.load_items()
logs_df = db.load_logs()

total_items = len(items_df)
total_stock = int(items_df["stock"].sum()) if total_items > 0 else 0

# 유통기한 위험 상품
danger_count = 0
warning_count = 0
if total_items > 0 and "expiry_date" in items_df.columns:
    for _, row in items_df.iterrows():
        exp = row.get("expiry_date", "")
        opened = row.get("opened_date", "")
        shelf = int(row.get("opened_shelf_days", 0))
        if exp:
            info = db.calc_expiry_status(str(exp), str(opened), shelf)
            if info["color"] in ("black", "red"):
                danger_count += 1
            elif info["color"] == "orange":
                warning_count += 1

# 재고 부족
low_stock = 0
if total_items > 0:
    low_stock = len(items_df[items_df["stock"] <= items_df["min_stock"]])

stat_badges([
    (str(total_items), "등록 상품"),
    (str(total_stock), "총 재고"),
    (str(len(logs_df)), "처리 이력"),
    (str(danger_count), "긴급 알림"),
])

st.divider()

# ── 빠른 메뉴 ──
st.markdown("### 빠른 시작")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="card" style="text-align:center; min-height:140px;">
        <p style="font-size:2rem; margin:0;">🏷️</p>
        <p style="font-weight:600; margin:0.5rem 0 0.25rem; color:#111827;">라벨 생성</p>
        <p style="font-size:0.75rem; color:#6b7280; margin:0;">엑셀 → QR → PDF</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="card" style="text-align:center; min-height:140px;">
        <p style="font-size:2rem; margin:0;">📦</p>
        <p style="font-weight:600; margin:0.5rem 0 0.25rem; color:#111827;">재고 관리</p>
        <p style="font-size:0.75rem; color:#6b7280; margin:0;">입출고 · 위치 · 재고</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="card" style="text-align:center; min-height:140px;">
        <p style="font-size:2rem; margin:0;">📱</p>
        <p style="font-weight:600; margin:0.5rem 0 0.25rem; color:#111827;">QR 스캔</p>
        <p style="font-size:0.75rem; color:#6b7280; margin:0;">스캔 즉시 조회/처리</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="card" style="text-align:center; min-height:140px;">
        <p style="font-size:2rem; margin:0;">📊</p>
        <p style="font-weight:600; margin:0.5rem 0 0.25rem; color:#111827;">대시보드</p>
        <p style="font-size:0.75rem; color:#6b7280; margin:0;">유통기한 · 알림 · 통계</p>
    </div>
    """, unsafe_allow_html=True)

st.info("👈 왼쪽 사이드바에서 메뉴를 선택하세요.")

# ── 차별점 안내 (상품 미등록 시) ──
if total_items == 0:
    st.markdown("""
    <div class="card">
        <div class="card-title">왜 칼퇴보장 QR 라벨기인가?</div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.75rem; font-size:0.85rem;">
            <div style="padding:0.75rem; background:#f0fdf4; border-radius:8px;">
                <b style="color:#166534;">✅ 완전 무료 & 무제한</b><br>
                <span style="color:#6b7280;">로그인 없이 1,000장 뽑아도 무료</span>
            </div>
            <div style="padding:0.75rem; background:#fef2f2; border-radius:8px;">
                <b style="color:#991b1b;">🔴 유통기한 D-Day 자동 표시</b><br>
                <span style="color:#6b7280;">임박 상품 빨간색 강조 — 시중 툴에 없는 기능</span>
            </div>
            <div style="padding:0.75rem; background:#eff6ff; border-radius:8px;">
                <b style="color:#1e40af;">🔒 데이터 보안 (No Server)</b><br>
                <span style="color:#6b7280;">서버 저장 없음, 브라우저에서 즉시 처리</span>
            </div>
            <div style="padding:0.75rem; background:#faf5ff; border-radius:8px;">
                <b style="color:#7c3aed;">📱 QR 스캔 → 실시간 관리</b><br>
                <span style="color:#6b7280;">유료 재고관리 프로그램 대체</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── 긴급 알림 ──
if danger_count > 0 or warning_count > 0 or low_stock > 0:
    st.markdown("### 알림")
    if danger_count > 0:
        st.markdown(
            f'<div class="alert alert-danger">🚨 유통기한 만료/임박 상품이 <b>{danger_count}건</b> 있습니다. 대시보드에서 확인하세요.</div>',
            unsafe_allow_html=True,
        )
    if warning_count > 0:
        st.markdown(
            f'<div class="alert alert-warning">⚠️ 유통기한 7일 이내 상품 <b>{warning_count}건</b></div>',
            unsafe_allow_html=True,
        )
    if low_stock > 0:
        st.markdown(
            f'<div class="alert alert-warning">📦 재고 부족 상품 <b>{low_stock}건</b> — 주문이 필요합니다.</div>',
            unsafe_allow_html=True,
        )

footer()
