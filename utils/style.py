"""공통 Tailwind 스타일 CSS + 헬퍼 함수"""

import streamlit as st

COMMON_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap');

html, body, [class*="st-"] {
    font-family: 'Noto Sans KR', sans-serif;
}
.block-container { max-width: 960px; padding-top: 2rem; }

/* 헤더 */
.hero {
    text-align: center;
    padding: 2rem 1rem 1.2rem;
    margin-bottom: 1.5rem;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 16px;
    color: white;
}
.hero h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 0.4rem; }
.hero p  { font-size: 0.95rem; opacity: 0.9; margin: 0; }

/* 카드 */
.card {
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    padding: 1.25rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.card-title {
    font-size: 0.8rem; font-weight: 600;
    color: #6b7280; text-transform: uppercase;
    letter-spacing: 0.5px; margin-bottom: 0.6rem;
}

/* 통계 */
.stat-row { display: flex; gap: 0.75rem; margin: 1rem 0; }
.stat-badge {
    flex: 1; text-align: center; padding: 0.9rem;
    background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 10px;
}
.stat-badge .num { font-size: 1.6rem; font-weight: 700; color: #111827; }
.stat-badge .label { font-size: 0.75rem; color: #6b7280; margin-top: 2px; }

/* 상태 뱃지 */
.badge {
    display: inline-block; padding: 2px 10px; border-radius: 9999px;
    font-size: 0.75rem; font-weight: 600;
}
.badge-green  { background: #d1fae5; color: #065f46; }
.badge-yellow { background: #fef3c7; color: #92400e; }
.badge-orange { background: #ffedd5; color: #9a3412; }
.badge-red    { background: #fee2e2; color: #991b1b; }
.badge-black  { background: #e5e7eb; color: #374151; }

/* 알림 박스 */
.alert {
    padding: 0.75rem 1rem; border-radius: 8px;
    margin: 0.5rem 0; font-size: 0.85rem; line-height: 1.5;
}
.alert-info    { background: #eff6ff; border: 1px solid #bfdbfe; color: #1e40af; }
.alert-warning { background: #fffbeb; border: 1px solid #fde68a; color: #92400e; }
.alert-danger  { background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; }
.alert-success { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; }

/* 푸터 */
.footer {
    text-align: center; padding: 1.2rem; margin-top: 2rem;
    font-size: 0.7rem; color: #9ca3af; border-top: 1px solid #f3f4f6;
}

/* 버튼 */
.stDownloadButton > button, .stButton > button[kind="primary"] {
    width: 100%;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white !important; border: none !important;
    padding: 0.7rem 1.5rem !important; border-radius: 10px !important;
    font-size: 0.95rem !important; font-weight: 600 !important;
}

/* file uploader */
[data-testid="stFileUploader"] {
    border: 2px dashed #d1d5db; border-radius: 12px; padding: 0.75rem;
}
</style>
"""


def inject_css():
    """공통 CSS 주입."""
    st.markdown(COMMON_CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str):
    """그라디언트 헤더."""
    st.markdown(f"""
    <div class="hero">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def card_start(title: str):
    st.markdown(f'<div class="card"><div class="card-title">{title}</div>', unsafe_allow_html=True)


def card_end():
    st.markdown('</div>', unsafe_allow_html=True)


def stat_badges(items: list[tuple[str, str]]):
    """[(값, 라벨), ...] → 통계 뱃지 행."""
    badges = "".join(
        f'<div class="stat-badge"><div class="num">{val}</div><div class="label">{label}</div></div>'
        for val, label in items
    )
    st.markdown(f'<div class="stat-row">{badges}</div>', unsafe_allow_html=True)


def status_badge(status: str) -> str:
    """상태 문자열 → 색상 뱃지 HTML."""
    color_map = {"정상": "green", "주의": "yellow", "위험": "red", "만료": "black", "폐기": "black"}
    c = color_map.get(status, "green")
    return f'<span class="badge badge-{c}">{status}</span>'


def footer():
    st.markdown("""
    <div class="footer">
        🔒 데이터 서버 저장 안 함 · 세션 종료 시 즉시 삭제<br>
        본 도구는 "있는 그대로(AS-IS)" 무료로 제공되며, 출력 결과물에 대한 최종 책임은 사용자에게 있습니다.<br>
        <span style="font-size:0.65rem;">사이드바 <b>⚖️ 이용약관</b>에서 개인정보 처리방침, 면책 조항, 오픈소스 라이선스를 확인할 수 있습니다.</span>
    </div>
    """, unsafe_allow_html=True)
