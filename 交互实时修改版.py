import re
import json
import time
import html
import textwrap
import base64
import hashlib
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI


st.set_page_config(
    page_title="教材课程思政智能分析平台",
    layout="wide"
)

HERO_IMAGE_PATH = Path(__file__).parent / "assets" / "hero-swimming-pool.png"
MAIN_BACKGROUND_PATH = Path(__file__).parent / "assets" / "main-students-flag.png"
SIDEBAR_BACKGROUND_PATH = Path(__file__).parent / "assets" / "sidebar-cherry-blossom.png"


@st.cache_data
def image_to_data_uri(image_path):
    image_bytes = Path(image_path).read_bytes()
    encoded = base64.b64encode(image_bytes).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def apply_page_styles():
    main_background_css = ""
    if MAIN_BACKGROUND_PATH.exists():
        main_background = image_to_data_uri(str(MAIN_BACKGROUND_PATH))
        main_background_css = f"""
            div[data-testid="stAppViewContainer"],
            section[data-testid="stMain"],
            div[data-testid="stMain"],
            main,
            section.main,
            .stMain,
            .main {{
                background:
                    linear-gradient(180deg, rgba(255, 255, 255, 0.08) 0%, rgba(255, 255, 255, 0.28) 100%),
                    url('{main_background}') !important;
                background-size: cover !important;
                background-position: center center !important;
                background-repeat: no-repeat !important;
                background-attachment: fixed !important;
            }}
        """

    sidebar_background_value = "linear-gradient(180deg, #f0f7ff 0%, #e8f3ff 48%, #e9f8f0 100%)"
    sidebar_background_extra = ""
    if SIDEBAR_BACKGROUND_PATH.exists():
        sidebar_background = image_to_data_uri(str(SIDEBAR_BACKGROUND_PATH))
        sidebar_background_value = (
            "linear-gradient(180deg, rgba(255, 255, 255, 0.18) 0%, rgba(246, 251, 255, 0.08) 48%, rgba(241, 250, 246, 0.20) 100%), "
            f"url('{sidebar_background}')"
        )
        sidebar_background_extra = """
                background-size: cover;
                background-position: center top;
                background-repeat: no-repeat;
        """

    styles = (
        textwrap.dedent("""
        <style>
            :root {
                --brand-blue: #1f5fbf;
                --brand-blue-dark: #123a73;
                --brand-green: #2f9e68;
                --ink: #111827;
                --muted: #526071;
                --line: #d9e2ef;
                --surface: #ffffff;
                --soft-blue: #eef6ff;
                --soft-green: #edf8f2;
            }
            .stApp {
                background:
                    radial-gradient(circle at 14% 8%, rgba(31, 95, 191, 0.12) 0, rgba(31, 95, 191, 0) 330px),
                    radial-gradient(circle at 88% 18%, rgba(47, 158, 104, 0.10) 0, rgba(47, 158, 104, 0) 330px),
                    linear-gradient(180deg, #dbeafe 0%, #e6f4ed 38%, #dfeaf8 100%) !important;
                background-attachment: fixed;
            }
            __MAIN_BACKGROUND_CSS__
            .block-container {
                padding-top: 3.4rem;
                padding-bottom: 3rem;
                max-width: 1220px;
                background: rgba(255, 255, 255, 0.18);
                border-left: 1px solid rgba(255, 255, 255, 0.62);
                border-right: 1px solid rgba(255, 255, 255, 0.62);
            }
            h1, h2, h3 {
                letter-spacing: 0;
                color: var(--ink);
            }
            .platform-hero {
                padding: 30px 32px;
                border: 1px solid rgba(31, 95, 191, 0.18);
                border-radius: 8px;
                background:
                    linear-gradient(90deg, rgba(255, 255, 255, 0.88) 0%, rgba(255, 255, 255, 0.68) 48%, rgba(255, 255, 255, 0.18) 100%),
                    linear-gradient(135deg, rgba(219, 234, 254, 0.98) 0%, rgba(191, 219, 254, 0.96) 52%, rgba(209, 250, 229, 0.96) 100%);
                background-size: cover;
                background-position: center right;
                box-shadow: 0 14px 30px rgba(31, 95, 191, 0.12);
                margin: 10px 0 18px 0;
            }
            div[data-testid="stFileUploader"] {
                background: rgba(255, 255, 255, 0.78);
                border: 1px dashed rgba(31, 95, 191, 0.35);
                border-radius: 8px;
                padding: 14px 16px;
                box-shadow: 0 8px 22px rgba(17, 24, 39, 0.035);
            }
            div[data-testid="stDataFrame"] {
                background: rgba(255, 255, 255, 0.84);
                border: 1px solid rgba(31, 95, 191, 0.14);
                border-radius: 8px;
                box-shadow: 0 8px 24px rgba(17, 24, 39, 0.035);
                overflow: hidden;
            }
            div[data-testid="stDataFrame"] [role="columnheader"] {
                background: #eef6ff;
                color: #123a73;
                font-weight: 700;
            }
            div[data-testid="stExpander"] {
                background: rgba(255, 255, 255, 0.78);
                border-color: rgba(31, 95, 191, 0.16);
                border-radius: 8px;
                box-shadow: 0 8px 24px rgba(17, 24, 39, 0.035);
            }
            .platform-title {
                font-size: 34px;
                line-height: 1.25;
                font-weight: 750;
                color: var(--brand-blue-dark);
                margin-bottom: 8px;
            }
            .platform-subtitle {
                font-size: 16px;
                line-height: 1.7;
                color: #2f3b4a;
                max-width: 880px;
            }
            .guide-grid {
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 14px;
                margin: 16px 0 24px 0;
            }
            .guide-card {
                border: 1px solid var(--line);
                border-radius: 8px;
                background: linear-gradient(180deg, rgba(255, 255, 255, 0.94) 0%, rgba(248, 251, 255, 0.9) 100%);
                padding: 16px 18px;
                min-height: 142px;
                box-shadow: 0 8px 24px rgba(17, 24, 39, 0.045);
            }
            .guide-card:nth-child(2) {
                background: linear-gradient(180deg, rgba(255, 255, 255, 0.94) 0%, rgba(233, 243, 255, 0.92) 100%);
                border-color: rgba(31, 95, 191, 0.2);
            }
            .guide-card:nth-child(3) {
                background: linear-gradient(180deg, rgba(255, 255, 255, 0.94) 0%, rgba(226, 245, 236, 0.92) 100%);
                border-color: rgba(47, 158, 104, 0.22);
            }
            .guide-card-title {
                font-size: 16px;
                font-weight: 700;
                color: var(--brand-blue-dark);
                margin-bottom: 8px;
            }
            .guide-card:nth-child(3) .guide-card-title {
                color: #17613e;
            }
            .guide-card-body {
                font-size: 14px;
                line-height: 1.7;
                color: var(--muted);
            }
            .section-note {
                border-left: 4px solid var(--brand-blue);
                background: linear-gradient(90deg, var(--soft-blue) 0%, #ffffff 100%);
                padding: 12px 14px;
                margin: 8px 0 16px 0;
                color: #2f3b4a;
                font-size: 14px;
                line-height: 1.7;
                border-radius: 0 8px 8px 0;
            }
            .upload-banner {
                border: 1px solid rgba(31, 95, 191, 0.2);
                border-left: 6px solid var(--brand-blue);
                border-radius: 8px;
                background:
                    linear-gradient(135deg, rgba(219, 234, 254, 0.96) 0%, rgba(220, 246, 233, 0.95) 100%);
                padding: 18px 20px;
                margin: 8px 0 14px 0;
                box-shadow: 0 10px 28px rgba(18, 58, 115, 0.08);
            }
            .upload-banner-title {
                color: var(--brand-blue-dark);
                font-size: 18px;
                font-weight: 750;
                margin-bottom: 6px;
            }
            .upload-banner-body {
                color: #2f3b4a;
                font-size: 14px;
                line-height: 1.7;
            }
            .upload-banner-body strong {
                color: #17613e;
            }
            .running-notice {
                border: 1px solid rgba(31, 95, 191, 0.24);
                border-left: 6px solid var(--brand-green);
                border-radius: 8px;
                background:
                    linear-gradient(135deg, rgba(240, 247, 255, 0.98) 0%, rgba(229, 248, 237, 0.96) 100%);
                padding: 16px 18px;
                margin: 18px 0 14px 0;
                box-shadow: 0 10px 28px rgba(18, 58, 115, 0.07);
            }
            .running-notice-title {
                color: var(--brand-blue-dark);
                font-size: 17px;
                font-weight: 750;
                margin-bottom: 6px;
            }
            .running-notice-body {
                color: #2f3b4a;
                font-size: 14px;
                line-height: 1.7;
            }
            .step-divider {
                display: flex;
                align-items: center;
                gap: 14px;
                margin: 24px 0 16px 0;
                color: var(--brand-blue-dark);
                font-size: 15px;
                font-weight: 750;
            }
            .step-divider::before,
            .step-divider::after {
                content: "";
                height: 1px;
                flex: 1;
                background: linear-gradient(90deg, rgba(31, 95, 191, 0), rgba(31, 95, 191, 0.38));
            }
            .step-divider::after {
                background: linear-gradient(90deg, rgba(31, 95, 191, 0.38), rgba(47, 158, 104, 0));
            }
            div[data-testid="stMetric"] {
                border: 1px solid var(--line);
                border-radius: 8px;
                padding: 14px 16px;
                background: linear-gradient(180deg, rgba(255, 255, 255, 0.94) 0%, rgba(240, 247, 255, 0.9) 100%);
                box-shadow: 0 8px 22px rgba(17, 24, 39, 0.04);
            }
            div[data-testid="stMetricLabel"] {
                color: var(--muted);
            }
            div[data-testid="stMetricValue"] {
                color: var(--ink);
            }
            div[data-testid="stTextInput"] input,
            div[data-testid="stTextArea"] textarea,
            div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
            div[data-testid="stNumberInput"] input {
                background-color: rgba(232, 236, 244, 0.96) !important;
                border: 1px solid rgba(120, 132, 153, 0.38) !important;
                color: #111827 !important;
                box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.62);
            }
            div[data-testid="stTextInput"] input::placeholder,
            div[data-testid="stTextArea"] textarea::placeholder {
                color: #737b8c !important;
                opacity: 1 !important;
            }
            div[data-testid="stTextInput"] input:focus,
            div[data-testid="stTextArea"] textarea:focus,
            div[data-testid="stNumberInput"] input:focus {
                background-color: rgba(226, 232, 242, 0.98) !important;
                border-color: rgba(31, 95, 191, 0.66) !important;
                box-shadow: 0 0 0 1px rgba(31, 95, 191, 0.18) !important;
            }
            .stDownloadButton button,
            .stButton button {
                border-radius: 6px;
                font-weight: 650;
            }
            .stButton button[kind="primary"] {
                background: var(--brand-blue);
                border-color: var(--brand-blue);
                color: #ffffff;
            }
            .stButton button[kind="primary"]:hover {
                background: var(--brand-blue-dark);
                border-color: var(--brand-blue-dark);
            }
            .stDownloadButton button {
                border-color: rgba(47, 158, 104, 0.55);
                color: #17613e;
                background: var(--soft-green);
            }
            .stDownloadButton button:hover {
                border-color: var(--brand-green);
                color: #0f4a2d;
                background: #ddf3e8;
            }
            section[data-testid="stSidebar"] {
                background: __SIDEBAR_BACKGROUND__;
                __SIDEBAR_BACKGROUND_EXTRA__
                border-right: 1px solid rgba(31, 95, 191, 0.14);
            }
            section[data-testid="stSidebar"] * {
                color: #1f2937;
            }
            section[data-testid="stSidebar"] input {
                color: #111827;
            }
            section[data-testid="stSidebar"] label,
            section[data-testid="stSidebar"] .stCaptionContainer {
                color: #1f2937;
            }
            @media (max-width: 900px) {
                .guide-grid {
                    grid-template-columns: 1fr;
                }
                .platform-title {
                    font-size: 28px;
                }
            }
        </style>
        """).replace("__MAIN_BACKGROUND_CSS__", main_background_css)
        .replace("__SIDEBAR_BACKGROUND__", sidebar_background_value)
        .replace("__SIDEBAR_BACKGROUND_EXTRA__", sidebar_background_extra)
        .strip()
    )

    st.markdown(
        styles,
        unsafe_allow_html=True
    )


def show_intro():
    hero_style = ""
    if HERO_IMAGE_PATH.exists():
        hero_image = image_to_data_uri(str(HERO_IMAGE_PATH))
        hero_style = (
            "background-image: "
            "linear-gradient(90deg, rgba(255,255,255,0.94) 0%, rgba(255,255,255,0.72) 48%, rgba(255,255,255,0.16) 100%), "
            f"url('{hero_image}');"
        )

    st.markdown(
        textwrap.dedent(f"""
        <div class="platform-hero" style="{hero_style}">
            <div class="platform-title">教材课程思政智能分析平台</div>
            <div class="platform-subtitle">
                面向外语教材文本的课程思政元素识别、人工复核、实时统计与结果导出。上传教材 Excel 后，平台会按指标体系识别文本中的思政元素，并支持在网页中直接修正指标、删除误判、查看总分和分布。
            </div>
        </div>
        """).strip(),
        unsafe_allow_html=True
    )

    st.markdown(
        textwrap.dedent("""
        <div class="guide-grid">
            <div class="guide-card">
                <div class="guide-card-title">1. 上传文件</div>
                <div class="guide-card-body">Excel 需包含课次、板块、文本三类列。列名可使用“课次/lesson”“板块/module”“文本/text”等。</div>
            </div>
            <div class="guide-card">
                <div class="guide-card-title">2. AI 识别与人工复核</div>
                <div class="guide-card-body">系统先识别最核心的二级指标。分析完成后，可在“人工修正指标”中调整，也可勾选“是否删除”排除误判。</div>
            </div>
            <div class="guide-card">
                <div class="guide-card-title">3. 实时统计与导出</div>
                <div class="guide-card-body">总体思政度会随修改实时变化，公式为 Σ（二级指标权重 × 出现次数）。最终结果可导出为 Excel。</div>
            </div>
        </div>
        """).strip(),
        unsafe_allow_html=True
    )


def section_note(text):
    st.markdown(
        f'<div class="section-note">{html.escape(text)}</div>',
        unsafe_allow_html=True
    )


def running_notice():
    st.markdown(
        textwrap.dedent("""
        <div class="running-notice">
            <div class="running-notice-title">正在调用 DeepSeek 进行分析</div>
            <div class="running-notice-body">
                分析期间请不要关闭网页、刷新页面或让电脑进入熄屏/睡眠状态。文本较多时可能需要等待几分钟，进度条会持续更新。
            </div>
        </div>
        """).strip(),
        unsafe_allow_html=True
    )


def step_divider(text):
    st.markdown(
        f'<div class="step-divider">{html.escape(text)}</div>',
        unsafe_allow_html=True
    )


def enable_fullscreen_editor():
    st.session_state["fullscreen_editor"] = True


def disable_fullscreen_editor():
    st.session_state["fullscreen_editor"] = False


def localize_preview_columns(df):
    rename_map = {
        "lesson": "课次",
        "module": "板块",
        "text": "文本",
        "第几课": "课次",
        "課次": "课次",
        "内容": "文本",
        "原文": "文本"
    }
    return df.rename(columns={col: rename_map.get(col, col) for col in df.columns})


def wrap_cell_text(value, width=34):
    text = clean_text(value)
    if not text:
        return ""
    return "\n".join(textwrap.wrap(text, width=width, break_long_words=True))


def format_score_table(df):
    display_df = df.rename(columns={
        "final_first_level": "一级指标",
        "final_second_level": "二级指标",
        "final_weight": "权重",
        "total_count": "出现次数",
        "ideology_score": "指标得分"
    })

    for col in ["权重", "指标得分"]:
        if col in display_df.columns:
            display_df[col] = pd.to_numeric(display_df[col], errors="coerce").round(3)

    return display_df


def show_upload_banner():
    st.markdown(
        textwrap.dedent("""
        <div class="upload-banner">
            <div class="upload-banner-title">请先上传教材 Excel</div>
            <div class="upload-banner-body">
                文件需包含 <strong>课次</strong>、<strong>板块</strong>、<strong>文本</strong> 三类列。上传后系统会先预览表格并自动识别列名，再开始 AI 分析。
            </div>
        </div>
        """).strip(),
        unsafe_allow_html=True
    )


apply_page_styles()


# =========================
# 1. 页面标题
# =========================

show_intro()


# =========================
# 2. 侧边栏：API 设置
# =========================

with st.sidebar:
    st.header("AI模型设置")
    st.caption("这里填写模型接口信息。API Key 只用于本次网页运行，不会写入导出的 Excel。")

    api_key = st.text_input(
        "DeepSeek API Key",
        type="password",
        placeholder="请输入你的 DeepSeek API Key"
    )

    base_url = st.text_input(
        "API地址",
        value="https://api.deepseek.com"
    )

    model_name = st.text_input(
        "模型名称",
        value="deepseek-v4-pro"
    )

    sleep_time = st.number_input(
        "每条分析间隔秒数",
        min_value=0.0,
        max_value=5.0,
        value=0.5,
        step=0.1
    )

    st.divider()
    st.subheader("判定原则")
    st.caption("系统会尽量选择文本最核心的一个二级指标，避免把标题、单词、普通例句过度解读为思政元素。")
    st.subheader("计分方式")
    st.caption("总分 = 各二级指标权重 × 对应出现次数，再求和。人工修正和删除会立即影响统计。")


# =========================
# 3. 权重与指标体系
# =========================

weights = {
    "国家发展战略": 0.065,
    "社会主义生态文明观": 0.057,
    "总体国家安全观": 0.065,
    "人类命运共同体": 0.072,
    "中国梦": 0.050,

    "国家繁荣昌盛": 0.083,
    "社会和谐稳定": 0.077,
    "人民安居乐业": 0.067,

    "中华优秀传统文化": 0.069,
    "中国革命文化": 0.051,
    "中国现代文化": 0.040,
    "国际多元文化": 0.054,

    "国家法制": 0.067,
    "公民守法": 0.054,

    "职业道德": 0.039,
    "职业素养": 0.050,
    "创新创业": 0.041
}

first_level_descriptions = {
    "政治认同": "通过外语课程的学习，学生树立正确的政治观念，更加深入地理解中国特色社会主义的核心价值观与发展理念；学生拥有国际视野，增强对国家政策、中国社会以及中国的国际地位的认同感。",
    "家国情怀": "通过外语课程的学习，学生形成浓厚的家国意识、强烈的社会责任感和坚定的个人全面发展观，从国家、社会、公民三个层面深入理解个人与中国社会发展紧密关系。",
    "文化素养": "通过外语课程的学习，学生深刻理解中国文化的多元性与丰富内涵，思考中国文化与其他国家文化的异同，提升跨文化素养，增强文化自信。",
    "宪法法治意识": "通过外语课程的学习，学生深刻理解依法治国理念，增强法律意识和社会责任感。",
    "职业道德修养": "通过外语课程的学习，学生深入理解职业道德规范，提升职业素养，培养国际视野下的职业精神，提高创新意识与创新能力。"
}

criteria = {
    "政治认同": {
        "国家发展战略": {
            "说明": "语篇内容体现科技创新发展与社会协调发展的理念，结合发展新质生产力的时代需求，帮助学生理解创新驱动发展战略的重要性，城乡、区域、经济与社会等方面协调发展的重要性，增强对国家整体性发展战略的理解。",
            "示例": "选用关于人工智能发展、绿色能源技术、城乡协调发展等主题的外语文章，介绍中国在全球科技创新领域的成就与贡献，如北斗导航系统的精准定位技术在物流运输和农业机械化中的应用，大幅提升了农村生产效率和生活水平，为中国实现城乡协调发展注入了强大动力。"
        },
        "社会主义生态文明观": {
            "说明": "语篇内容体现可持续发展与绿色发展理念，帮助学生树立尊重自然、顺应自然、保护自然的生态文明理念，理解人与自然和谐共生的重要性，思考中国在生态保护与经济协调发展中的贡献与成效。",
            "示例": "选用外语材料描述中国的绿色发展实践，如“清洁能源替代”“生态环境治理”案例，如青海三江源保护区。"
        },
        "总体国家安全观": {
            "说明": "语篇内容体现中国特色国家安全道路，帮助学生理解以人民安全为宗旨，以政治安全为根本，以经济安全为基础，以军事、科技、文化、社会安全为保障，以促进国际安全为依托的总体国家安全观。",
            "示例": "讨论中国应对网络安全或能源安全挑战的措施，结合习近平总书记关于总体国家安全观的讲话进行理解。"
        },
        "人类命运共同体": {
            "说明": "语篇内容体现开放与合作的人类命运共同体理念，帮助学生理解相互依存的国际权力观、共同利益观和全球治理观，思考开放合作在推动世界共同发展的中国方案及其意义。",
            "示例": "涉及全球治理内容，讨论中国提出“一带一路”倡议对促进全球经济发展和文化交流的作用。"
        },
        "中国梦": {
            "说明": "语篇内容体现实现中华民族伟大复兴的中国梦，帮助学生深刻理解“两个一百年”的奋斗目标，激励学生为实现国家富强、民族振兴、人民幸福而不懈努力。",
            "示例": "学习外语素材中对“两个一百年”奋斗目标的阐释，如在国际会议或官方文件中的表述。"
        }
    },
    "家国情怀": {
        "国家繁荣昌盛": {
            "说明": "语篇内容体现富强、民主、文明、和谐的国家层面的价值目标，帮助学生理解我国社会主义现代化建设的具体目标及其取得的标志性成果。",
            "示例": "通过外语材料讲述中国现代化建设成果，如高铁技术出口或亚投行对区域发展的贡献。"
        },
        "社会和谐稳定": {
            "说明": "语篇内容体现自由、平等、公正、法治的社会层面的价值取向，帮助学生理解发展成果共享、构建中国特色美好社会的生动内涵。",
            "示例": "利用关于社会公平和共享经济的外语文章，分析中国特色社会保障体系的成效。"
        },
        "人民安居乐业": {
            "说明": "语篇内容体现爱国、敬业、诚信、友善的公民个人层面的价值准则，帮助学生理解作为公民应履行的义务与应遵循的行为准则。",
            "示例": "选用描述爱国、敬业、诚信、友善的公民案例，如张桂梅以无私奉献的精神创办免费女子高中，帮助贫困女孩改变命运，充分体现了爱国、敬业等价值准则。"
        }
    },
    "文化素养": {
        "中华优秀传统文化": {
            "说明": "语篇内容体现中华优秀传统文化，突出以爱国主义为核心的民族精神，帮助学生理解在特定的自然环境、经济结构、政治体系、社会制度、意识形态的作用下形成并积累传承下来的中国古代文化及其对现代社会的深远影响。",
            "示例": "学习包含中国传统节日（如春节、端午节）介绍的外语材料，理解其中蕴含的民族精神和文化价值。"
        },
        "中国革命文化": {
            "说明": "语篇内容体现中国共产党领导的革命文化，突出以改革创新为核心的时代精神，阐释改革开放以来中国社会的伟大变革及其文化意义，帮助学生理解党的领导在中国社会变革中的文化主导作用。",
            "示例": "选用讲述长征精神或红色文化的外语材料，如翻译长征故事中的经典片段，学习中国革命的历史与意义。"
        },
        "中国现代文化": {
            "说明": "语篇内容体现中国特色社会主义先进文化，帮助学生理解现今的生活方式和科技水平下形成的物质文化、精神文化、社会文化、行为文化、观念文化。",
            "示例": "通过外语材料讨论中国新型文化，如上海进博会的成功举办或深圳的创新文化，理解当代中国在全球的文化影响力。"
        },
        "国际多元文化": {
            "说明": "语篇内容体现跨文化理解与交流能力的培养，帮助学生了解不同文化背景下的价值观、行为模式与交流习惯，增强学生在全球化背景下的文化适应能力与包容意识。",
            "示例": "选用关于中外节日文化差异的外语材料，如对春节与圣诞节庆祝方式的比较，引导学生认识文化多样性的意义，并思考如何在跨文化交流中有效表达中国文化，同时尊重其他文化。"
        }
    },
    "宪法法治意识": {
        "国家法制": {
            "说明": "语篇内容体现党和国家全面依法治国的新理念、新思想、新战略，帮助学生牢固树立法治观念，坚定走中国特色社会主义法治道路的理想和信念。",
            "示例": "学习关于中国法治进程的外语文章，如《中华人民共和国宪法》修订的外媒报道，理解中国依法治国的实践。"
        },
        "公民守法": {
            "说明": "语篇内容体现公民在参与社会事务中的法律责任意识，帮助学生提高运用法治思维和法治方式维护自身权利、参与社会公共事务、化解矛盾纠纷的意识和能力。",
            "示例": "利用关于公民责任和权利的外语材料，如环保法的实施或劳动法的保护案例，讨论法律在公民日常生活中的作用。"
        }
    },
    "职业道德修养": {
        "职业道德": {
            "说明": "语篇内容体现在跨文化交流、国际合作等多领域中的职业道德，培养学生在国际视野中推动社会进步的责任意识。",
            "示例": "选用描述国际合作中职业道德的重要性的外语文章，如跨文化团队中的诚信与责任案例。"
        },
        "职业素养": {
            "说明": "语篇内容体现自我规划、终身学习的职业素养，帮助学生理解在职业发展中如何通过自我反思、持续学习与能力提升，实现个人价值与职业目标的协调统一。",
            "示例": "选用关于职业生涯规划的案例，如成功人士的成长经历，引导学生分析如何通过设定目标、学习新技能和应对挑战实现职业突破，帮助学生培养主动发展的意识和终身学习的能力。"
        },
        "创新创业": {
            "说明": "语篇内容体现适应时代、持续发展的创新创业精神，鼓励学生“敢闯会创”，帮助学生在不断变化的全球化职业环境中增强创新精神、创造意识和创业能力。",
            "示例": "通过外语案例学习成功创业者的经历，如讲述中国青年利用科技创新创办企业的故事，激发学生的创新意识。"
        }
    }
}

indicator_to_first = {}
for first_level, second_dict in criteria.items():
    for second_level in second_dict:
        indicator_to_first[second_level] = first_level

valid_indicators = list(indicator_to_first.keys())


def build_criteria_text():
    lines = []
    for first_level, second_dict in criteria.items():
        lines.append(f"一级指标：{first_level}")
        lines.append(f"一级指标说明：{first_level_descriptions.get(first_level, '')}")
        for second_level, detail in second_dict.items():
            lines.append(f"二级指标：{second_level}")
            lines.append(f"二级指标说明：{detail['说明']}")
            lines.append(f"示例：{detail['示例']}")
        lines.append("")
    return "\n".join(lines)


criteria_text = build_criteria_text()


# =========================
# 4. 工具函数
# =========================

def clean_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = text.replace("\u3000", " ")# 将全角空格替换为半角空格，避免误判
    text = re.sub(r"\s+", " ", text)#将连续的空白字符替换为单个空格，避免因为全角空格或多余空格导致的误判
    return text.strip()#strip 是为了避免全角空格或多余空格导致的误判 默认去掉字符串首位的空白字符（包括全角和半角空格）


def is_ascii_text(text):
    try:
        str(text).encode("ascii")#如果能成功编码为 ASCII（全是英文字符），说明文本中没有中文或特殊字符
        return True
    except UnicodeEncodeError:
        return False


def validate_api_settings(api_key, base_url, model_name):
    api_key = str(api_key).strip()
    base_url = str(base_url).strip()
    model_name = str(model_name).strip()

    if not api_key:
        return None, "请先在左侧输入 DeepSeek API Key。"

    if not is_ascii_text(api_key):
        return None, "API Key 里含有中文或特殊字符，请重新复制 DeepSeek 的英文 key，不要填入说明文字。"

    if not base_url:
        return None, "API地址不能为空。"

    if not is_ascii_text(base_url):
        return None, "API地址里含有中文或特殊字符，请使用类似 https://api.deepseek.com 的地址。"

    if not model_name:
        return None, "模型名称不能为空。"

    if not is_ascii_text(model_name):
        return None, "模型名称里含有中文或特殊字符，请使用类似 deepseek-chat 的模型名。"

    return {
        "api_key": api_key,
        "base_url": base_url,
        "model_name": model_name
    }, None


def find_column(df, possible_names):#在 DataFrame 的列名中查找可能的列名，返回第一个匹配的列名。如果没有找到匹配的列名，则返回 None。
    for name in possible_names:
        if name in df.columns:
            return name
    return None


def is_discourse_module(module):#判断一个板块名称是否属于会话、阅读或课外拓展等需要分析的文本模块。会先清洗文本，去掉无效文本和过短的文本，然后检查是否包含相关关键词。
    module = clean_text(module)
    module = re.sub(r"\s+", "", module)
    discourse_keywords = [
        "会话", "会話",
        "阅读", "読解",
        "课外拓展", "課外拓展", "拓展"
    ]
    return any(keyword in module for keyword in discourse_keywords)


def build_discourse_text(texts):#将多条文本合并为一个文本，供 AI 分析使用。会先清洗文本，去掉无效文本和过短的文本，然后用换行符分隔每条文本，并在前面加上序号，形成一个有序列表的形式。
    clean_texts = [clean_text(text) for text in texts if clean_text(text)]
    return "\n".join(#将清洗后的文本用换行符分隔
        f"{index + 1}. {text}"#在每条文本前面加上序号，形成一个有序列表的形式
        for index, text in enumerate(clean_texts)#enumerate 是一个内置函数，可以同时获取列表的索引和值，这里用来给每条文本加上序号
    )


def split_discourse_sentences(text):
    if pd.isna(text):#如果文本是 NaN（缺失值），说明没有有效文本可以分析，直接返回一个空列表。
        return []

    raw_text = str(text).replace("\u3000", " ")
    if not clean_text(raw_text):
        return []

    sentences = []
    seen = set()

    def add_candidate(candidate):
        candidate = clean_text(candidate)
        if not candidate or should_skip_text(candidate):
            return
        key = normalize_text_for_dedup(candidate)#对候选句子进行去重规范化，得到一个 key，用于判断这个句子是否已经在 seen 集合中出现过。如果 key 是空字符串，说明这个候选句子没有有效内容，可以直接跳过。如果 key 不在 seen 集合中，说明这是一个新的句子，可以添加到 sentences 列表中，并将 key 添加到 seen 集合中，以避免后续出现重复的句子。
        if key and key not in seen:#如果这个候选句子的去重规范化文本不在 seen 集合中，说明它是一个新的句子，可以添加到 sentences 列表中，并将它的去重规范化文本添加到 seen 集合中，以避免后续出现重复的句子。
            sentences.append(candidate)
            seen.add(key)

    numbered_text = re.sub(r"\s*(\d+[\.．、]\s*)", r"\n\1", raw_text)#在文本中找到所有的数字序号（如 1.、2.、3. 或 1．、2．、3．等），并在它们前面加上一个换行符，以便后续按行分割文本。这样做的目的是将文本中的每个序号开头的部分作为一个独立的段落，方便后续提取核心句子。
    parts = [part for part in re.split(r"\n+", numbered_text) if clean_text(part)]#split 是一个内置函数，可以根据指定的分隔符将字符串分割成多个部分，这里用换行符作为分隔符，将文本分割成多个段落。然后用列表推导式过滤掉那些清洗后没有有效内容的段落，得到一个只包含有效段落的列表 parts。

    for part in parts:
        line = clean_text(re.sub(r"^\d+[\.．、]\s*", "", part))#在每个段落的开头找到数字序号（如 1.、2.、3. 或 1．、2．、3．等），并将它们去掉，以便后续提取核心句子。这样做的目的是将每个段落中的序号去掉，得到一个更干净的文本行，方便后续提取核心句子。
        if not line:
            continue

        if len(line) <= 120:#如果这个段落的长度不超过 120 个字符，说明它可能已经是一个核心句子了，可以直接添加到候选句子列表中，而不需要再进一步分割成更小的句子。这样做的目的是避免过度分割那些本来就比较短的段落，保持它们的完整性。
            add_candidate(line)
            continue

        chunks = re.findall(r"[^。！？!?]+[。！？!?]?[」』”\"]?", line)#findall 是一个内置函数，可以根据指定的正则表达式在字符串中找到所有匹配的部分，并返回一个列表。这里的正则表达式 r"[^。！？!?]+[。！？!?]?[」』”\"]?" 的意思是：匹配一个或多个不是句号、问号、感叹号的字符，后面可以跟着一个可选的句号、问号、感叹号，最后可以跟着一个可选的引号（包括中文引号和英文引号）。这样做的目的是将较长的段落进一步分割成更小的句子，以便更准确地提取核心句子。
        for chunk in chunks:
            add_candidate(chunk)

    return sentences


def sentence_similarity_score(sentence, evidence):#
    sentence_norm = normalize_text_for_dedup(sentence)
    evidence_norm = normalize_text_for_dedup(evidence)

    if not sentence_norm or not evidence_norm:
        return 0

    if evidence_norm in sentence_norm:
        return 100 + len(evidence_norm)

    if sentence_norm in evidence_norm:
        return 80 + len(sentence_norm)

    evidence_chars = set(evidence_norm)
    if not evidence_chars:
        return 0

    common_count = sum(1 for char in sentence_norm if char in evidence_chars)
    return common_count / max(len(sentence_norm), len(evidence_norm))


def extract_discourse_sentence(text, evidence):
    sentences = split_discourse_sentences(text)
    if not sentences:
        return clean_text(evidence) or clean_text(text)

    best_sentence = max(
        sentences,
        key=lambda sentence: sentence_similarity_score(sentence, evidence)
    )
    best_score = sentence_similarity_score(best_sentence, evidence)

    if best_score <= 0:
        return clean_text(evidence) or clean_text(text)

    return best_sentence


def should_skip_text(text):
    text = clean_text(text)

    if text == "":
        return True

    if text.lower() == "nan":
        return True

    if re.fullmatch(r"[\d\s\-—_]+", text):
        return True

    if len(text) <= 4:
        return True

    section_names = [
        "単語", "词语", "本文", "会話", "会话",
        "読解", "阅读", "練習", "练习",
        "文法", "语法", "表現", "表达",
        "問題", "问题", "例文", "例句"
    ]

    if text in section_names:
        return True

    lesson_title_patterns = [
        r"^第\s*\d+\s*[課课]",
        r"^ユニット\s*\d+",
        r"^Unit\s*\d+",
        r"^Lesson\s*\d+"
    ]

    for pattern in lesson_title_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return True

    sentence_markers = [
        "。", "？", "！",
        "です", "ます", "でした", "ました",
        "だ", "である", "する", "した",
        "ください", "ましょう",
        "と思います", "と言います"
    ]

    if len(text) <= 8 and not any(marker in text for marker in sentence_markers):
        return True

    return False


def normalize_text_for_dedup(text):
    text = clean_text(text)
    prefix_patterns = [
        r"^\s*(?:阅读|読解|文法|语法|練習|练习|例文|例句|例|問題|问题|問)\s*[\d一二三四五六七八九十①②③④⑤⑥⑦⑧⑨⑩]*\s*[\)）\.．、,，:：-]*\s*",
        r"^\s*[\(（]?\s*(?:\d+|[一二三四五六七八九十]+)\s*[\)）\.．、,，:：-]\s*",
        r"^\s*[①②③④⑤⑥⑦⑧⑨⑩]\s*",
        r"^\s*[A-Za-z][\.．、,，:：]\s*",
    ]
    changed = True
    while changed:
        changed = False
        for pattern in prefix_patterns:
            new_text = re.sub(pattern, "", text)
            if new_text != text:
                text = new_text
                changed = True
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[。．\.、,，；;：:「」『』（）\(\)【】\[\]！？!?]", "", text)
    return text


def result_dedup_key(lesson, text, second_level):
    return (
        clean_text(lesson),
        normalize_text_for_dedup(text),
        clean_text(second_level)
    )


def row_dedup_key(row):
    second_level = clean_text(row.get("人工修正指标", ""))
    if second_level not in valid_indicators:
        second_level = clean_text(row.get("second_level", ""))
    return result_dedup_key(
        row.get("lesson", ""),
        row.get("text", ""),
        second_level
    )


def parse_json_safely(content):
    content = content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", content, re.S)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    return {"matches": []}


def post_filter_result(item):
    text = clean_text(item.get("text", ""))
    second_level = clean_text(item.get("second_level", ""))
    reason = clean_text(item.get("reason", ""))
    evidence = clean_text(item.get("evidence", ""))

    if len(evidence) <= 3:
        return None

    japanese_keywords = [
        "日本", "日本の", "日本では",
        "みどりの日", "成人の日", "文化の日", "昭和の日",
        "こどもの日", "七五三", "お盆", "ひな祭り"
    ]

    if any(k in text for k in japanese_keywords):
        if second_level == "中华优秀传统文化":
            item["second_level"] = "国际多元文化"
            item["first_level"] = "文化素养"
            item["weight"] = weights["国际多元文化"]
            item["weighted_score"] = weights["国际多元文化"]
            item["reason"] = "文本涉及日本文化内容，修正为国际多元文化。"

    green_keywords = ["みどりの日", "植树节", "植樹", "緑", "绿色", "自然"]
    ecology_keywords = ["生态文明", "绿色发展", "人与自然和谐共生", "可持续发展"]

    if second_level == "社会主义生态文明观":
        if any(k in text for k in green_keywords) and not any(k in text + reason for k in ecology_keywords):
            return None

    personal_effort_keywords = ["あきらめない", "努力", "坚持", "頑張", "克服", "不放弃"]

    if second_level in ["人民安居乐业", "国家繁荣昌盛", "社会和谐稳定"]:
        if any(k in text for k in personal_effort_keywords):
            return None

    return item


def analyze_one_text(
    client,
    model_name,
    lesson,
    module,
    text,
    max_retries=2,
    timeout_seconds=60,
    force_discourse=None,
    context_hint=""
):
    discourse_module = is_discourse_module(module) if force_discourse is None else force_discourse
    discourse_rules = ""
    discourse_extra_rule = ""
    if discourse_module:
        discourse_rules = """
19. 如果板块是“会话”“阅读”“课外拓展”或相近名称，请先把文本当作完整语篇整体判断；确认语篇确有课程思政元素后，再只选取最能体现该元素的完整原句作为 evidence。
20. 对“会话”“阅读”“课外拓展”类板块，evidence 不要返回整篇文章，也不要只返回零散词组；请返回含有课程思政要素的一句完整原文，必要时可包含相邻一句。
"""
        discourse_extra_rule = """
特别注意：当前板块属于“会话 / 阅读 / 课外拓展”类语篇板块。
- 请先整体阅读语篇，判断哪些原句确实包含课程思政要素。
- 可以输出多条 matches；每一条对应一个含育人要素的完整原句或相邻两句。
- 同一个二级指标如果出现在不同原句中，可以分别输出，不要合并成一条。
- 不要为了凑数量输出无明确育人要素的普通句子。
"""

    system_prompt = f"""
你是一名严谨的外语教材课程思政元素分析专家。
请根据给定指标体系，判断教材文本体现了哪些最核心的课程思政二级指标。

重要规则：
1. 只根据文本内容判断，不要过度联想。
2. 普通短文本原则上只选择 1 个最核心的二级指标；普通长文本如果确实包含多个清晰、不同的课程思政要素，最多可输出 2 个不同二级指标，并分别给出依据。
3. 不允许为了全面而过度联想。
4. 如果多个指标都可以解释，优先选择最贴近文本主题的指标；只有当第二个指标有独立文本依据时，才输出第二个。
5. 如果没有明显对应指标，返回空列表。
6. 二级指标必须从给定列表中选择。
7. 仅出现节日名称、标题、单个词语（或多个词语连在一起同时出现），不要判定为课程思政元素。需要有主语或者语境才能判断。
8. 只有文本包含文化说明、价值意义、行为引导、情感态度、能力培养或跨文化比较时，才可判断。
9. 日本节日、日本文化、外国文化不能归为“中华优秀传统文化”，应优先考虑“国际多元文化”。
10. “绿色”“自然”“植树”“みどりの日”等词不能自动归入“社会主义生态文明观”，除非文本明确体现生态文明、绿色发展、人与自然和谐共生等价值。
11. “努力”“坚持”“不放弃”等个人品质，不要牵强归入“家国情怀”。
12. 当文本中出现“宪法”“法律”“制度”等词语时，不得自动归入“中国宪法精神”或“国家法制”。必须判断其指向对象。
13. 如果文本讨论的是中国宪法、中国法律、依法治国、社会主义法治、中国国家制度等内容，才可归入“宪法精神/国家法制”。
14. 如果文本讨论的是日本宪法、日本法律、日本社会制度，或其他外国法律制度，应优先归入“国际多元文化”或“跨文化理解”，不得归入“中国宪法精神”，除非文本明确引导学生联系中国法治建设。
15. 课次和板块只用于定位，不作为判断依据；不得因为板块名称推断课程思政元素。
16. evidence 必须尽量截取或紧贴原文，不要写泛泛解释。
17. 如果判断依据不充分，宁可返回空列表，不要为了匹配指标而勉强归类。
18. 输出必须是 JSON，不要输出多余解释。
19. 对每个已经识别出的课程思政元素，必须继续判断 presentation，只能填写“显性”或“隐性”。
20. 显性提示：文本直接说明某种育人价值、意义、态度、教育目标，或直接解释某种价值为什么重要、必要、有意义。
21. 隐性提示：文本没有直接说明育人价值本身，而是通过叙事文本、人物行为、对话、场景、结果、命令文、请求文、劝诱文等方式，让读者间接理解或接受某种行为规范与价值取向。
22. 特别注意：日文命令文、请求文、劝诱文，例如「〜してください」「〜しなさい」「〜しましょう」「〜ましょう」「〜しなければならない」等，如果只是要求某种行为，而没有直接说明背后的价值意义，应判断为“隐性”，不要因为语气直接就判断为“显性”。
23. 如果已经识别出课程思政元素，但文本没有直接明说价值意义，presentation 默认判断为“隐性”。
{discourse_rules}
{discourse_extra_rule}
"""

    context_hint = clean_text(context_hint)
    context_hint_text = ""
    if context_hint:
        context_hint_text = f"""
整体语篇主题提示：
{context_hint}

说明：
1. 主题提示来自完整语篇，请结合这些主题、关键词和候选二级指标理解当前句在语篇中的作用。
2. 如果当前句与整体主题、关键词或候选指标有明确关联，并且在语篇中承担育人表达，可以识别为相应课程思政元素。
3. 最终 evidence 仍必须来自当前文本原句或紧贴当前文本，不能只依据主题提示硬套指标。
4. 如果当前句只是普通叙述，脱离整体语篇也无法支撑明确育人价值，请返回空列表。
"""

    user_prompt = f"""
下面是指标体系：

{criteria_text}

{context_hint_text}

请分析以下教材文本：

课次：{lesson}
板块：{module}
文本内容：
{text}

可选二级指标：
{valid_indicators}

请严格输出 JSON：

{{
  "matches": [
    {{
      "second_level": "二级指标名称",
      "presentation": "显性或隐性，只能填写显性或隐性",
      "evidence": "文本依据",
      "reason": "简要说明为什么属于该指标"
    }}
  ]
}}

如果没有任何课程思政元素，请输出：

{{
  "matches": []
}}
"""

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0,
                timeout=timeout_seconds
            )

            content = response.choices[0].message.content.strip()
            data = parse_json_safely(content)
            matches = data.get("matches", [])
            if discourse_module:
                max_matches = 20
            else:
                max_matches = 2 if len(clean_text(text)) > 20 else 1
            matches = matches[:max_matches]

            results = []
            seen = set()

            for item in matches:
                second_level = clean_text(item.get("second_level", ""))

                if second_level not in valid_indicators:
                    continue

                first_level = indicator_to_first[second_level]
                weight = weights[second_level]

                evidence = clean_text(item.get("evidence", ""))
                presentation = clean_text(item.get("presentation", ""))
                if presentation not in ["显性", "隐性"]:
                    presentation = "隐性"
                result_text = text
                if discourse_module:
                    result_text = extract_discourse_sentence(text, evidence)

                seen_key = (
                    normalize_text_for_dedup(result_text),
                    second_level
                ) if discourse_module else second_level

                if seen_key in seen:
                    continue

                seen.add(seen_key)

                result_item = {
                    "lesson": lesson,
                    "module": module,
                    "text": result_text,
                    "first_level": first_level,
                    "second_level": second_level,
                    "presentation": presentation,
                    "evidence": evidence or result_text,
                    "reason": clean_text(item.get("reason", "")),
                    "count": 1,
                    "weight": weight,
                    "weighted_score": weight,
                    "人工确认": "",
                    "人工修正一级指标": "",
                    "人工修正指标": "",
                    "备注": "",
                    "是否删除": False
                }

                result_item = post_filter_result(result_item)

                if result_item is not None:
                    results.append(result_item)

            return results, None

        except Exception as e:
            last_error = e
            if attempt < max_retries:
                time.sleep(1 + attempt)

    return [], last_error


def analyze_discourse_themes(client, model_name, lesson, module, text, max_retries=2, timeout_seconds=60):
    system_prompt = """
你是一名严谨的外语教材课程思政元素分析专家。
请先从完整语篇中提取与课程思政相关的主题关键词，用于后续逐句识别。

重要规则：
1. 只根据语篇原文提取主题，不要过度联想。
2. 主题必须能和给定课程思政二级指标发生明确关联。
3. 如果语篇整体没有明显课程思政主题，返回 has_ideology=false。
4. keywords 输出 3-8 个关键词或短语。
5. candidate_indicators 必须从可选二级指标中选择，最多 5 个。
6. 输出必须是 JSON，不要输出多余解释。
"""

    user_prompt = f"""
下面是指标体系：

{criteria_text}

请阅读以下完整语篇，提取课程思政相关主题：

课次：{lesson}
板块：{module}
文本内容：
{text}

可选二级指标：
{valid_indicators}

请严格输出 JSON：

{{
  "has_ideology": true,
  "themes": ["主题1", "主题2"],
  "keywords": ["关键词1", "关键词2"],
  "candidate_indicators": ["二级指标1", "二级指标2"],
  "reason": "简要说明整体语篇为什么含有课程思政主题"
}}

如果没有明显课程思政主题，请输出：

{{
  "has_ideology": false,
  "themes": [],
  "keywords": [],
  "candidate_indicators": [],
  "reason": ""
}}
"""

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0,
                timeout=timeout_seconds
            )

            content = response.choices[0].message.content.strip()
            data = parse_json_safely(content)
            has_ideology = bool(data.get("has_ideology", False))
            themes = [
                clean_text(theme)
                for theme in data.get("themes", [])
                if clean_text(theme)
            ][:5]
            keywords = [
                clean_text(keyword)
                for keyword in data.get("keywords", [])
                if clean_text(keyword)
            ][:8]
            candidate_indicators = [
                clean_text(indicator)
                for indicator in data.get("candidate_indicators", [])
                if clean_text(indicator) in valid_indicators
            ][:5]
            reason = clean_text(data.get("reason", ""))

            if not has_ideology or (not themes and not keywords and not candidate_indicators):
                return {
                    "has_ideology": False,
                    "themes": [],
                    "keywords": [],
                    "candidate_indicators": [],
                    "reason": ""
                }, None

            return {
                "has_ideology": True,
                "themes": themes,
                "keywords": keywords,
                "candidate_indicators": candidate_indicators,
                "reason": reason
            }, None

        except Exception as e:
            last_error = e
            if attempt < max_retries:
                time.sleep(1 + attempt)

    return None, last_error


def build_discourse_context_hint(theme_data):
    if not theme_data or not theme_data.get("has_ideology"):
        return ""

    lines = []
    if theme_data.get("themes"):
        lines.append("整体主题：" + "、".join(theme_data["themes"]))
    if theme_data.get("keywords"):
        lines.append("关键词：" + "、".join(theme_data["keywords"]))
    if theme_data.get("candidate_indicators"):
        lines.append("候选二级指标：" + "、".join(theme_data["candidate_indicators"]))
    if theme_data.get("reason"):
        lines.append("整体判断依据：" + theme_data["reason"])

    return "\n".join(lines)


def analyze_discourse_texts(client, model_name, lesson, module, texts, sleep_time=0):
    discourse_text = build_discourse_text(texts)
    theme_data, theme_error = analyze_discourse_themes(
        client,
        model_name,
        lesson,
        module,
        discourse_text
    )

    call_count = 1
    empty_count = 0

    if theme_error is not None:
        return [], theme_error, call_count, empty_count

    if not theme_data or not theme_data.get("has_ideology"):
        return [], None, call_count, 1

    context_hint = build_discourse_context_hint(theme_data)

    sentence_candidates = []
    seen_sentences = set()
    for text in texts:
        sentence = clean_text(text)
        if should_skip_text(sentence):
            continue
        sentence_key = normalize_text_for_dedup(sentence)
        if sentence_key and sentence_key not in seen_sentences:
            sentence_candidates.append(sentence)
            seen_sentences.add(sentence_key)

    if not sentence_candidates:
        return [], None, call_count, 1

    results = []
    errors = []
    for sentence in sentence_candidates:
        sentence_result, sentence_error = analyze_one_text(
            client,
            model_name,
            lesson,
            module,
            sentence,
            force_discourse=False,
            context_hint=context_hint
        )
        call_count += 1

        if sentence_error is not None:
            errors.append(sentence_error)
            continue

        if not sentence_result:
            empty_count += 1
        results.extend(sentence_result)

        time.sleep(sleep_time)

    if results:
        return results, None, call_count, empty_count

    if errors and len(errors) == len(sentence_candidates):
        return [], errors[0], call_count, empty_count

    return [], None, call_count, empty_count


def recalc_columns(df):
    df = df.copy()

    if "是否删除" not in df.columns:
        df["是否删除"] = False

    df = df[df["是否删除"] != True].copy()

    if df.empty:
        return df

    # 如果人工修正指标不为空，则以人工修正为最终指标
    df["final_second_level"] = df.apply(
        lambda row: clean_text(row["人工修正指标"])
        if clean_text(row.get("人工修正指标", "")) in valid_indicators
        else clean_text(row.get("second_level", "")),
        axis=1
    )
    df = df[df["final_second_level"].isin(valid_indicators)].copy()

    if df.empty:
        return df

    df["_text_norm"] = df["text"].apply(normalize_text_for_dedup)
    df = df.drop_duplicates(
        subset=["lesson", "_text_norm", "final_second_level"]
    ).drop(columns=["_text_norm"])

    df["auto_first_level"] = df["final_second_level"].map(indicator_to_first)
    df["final_first_level"] = df["auto_first_level"]
    df["final_weight"] = df["final_second_level"].map(weights)
    df["final_count"] = 1
    df["final_weighted_score"] = df["final_weight"] * df["final_count"]

    return df


def make_manual_result_row(lesson, module, text, first_level, second_level, presentation, evidence, reason, note):
    final_first_level = first_level if first_level in criteria else indicator_to_first[second_level]
    weight = weights[second_level]

    return {
        "lesson": clean_text(lesson),
        "module": clean_text(module),
        "text": clean_text(text),
        "first_level": final_first_level,
        "second_level": second_level,
        "presentation": clean_text(presentation),
        "evidence": clean_text(evidence) or clean_text(text),
        "reason": clean_text(reason) or "人工补充识别结果。",
        "count": 1,
        "weight": weight,
        "weighted_score": weight,
        "人工确认": "人工补充",
        "人工修正一级指标": first_level if first_level in criteria else "",
        "人工修正指标": second_level,
        "备注": clean_text(note),
        "是否删除": False,
        "人工补充": True
    }


def make_indicator_score_table(final_df):
    columns = [
        "final_first_level",
        "final_second_level",
        "final_weight",
        "total_count",
        "计算公式",
        "ideology_score"
    ]

    if final_df.empty:
        return pd.DataFrame(columns=columns)

    indicator_score = (
        final_df
        .groupby(["final_first_level", "final_second_level", "final_weight"], as_index=False)
        .agg(total_count=("final_count", "sum"))
    )
    indicator_score["ideology_score"] = (
        indicator_score["final_weight"] * indicator_score["total_count"]
    )
    indicator_score["计算公式"] = indicator_score.apply(
        lambda row: f"{row['final_weight']:.3f} × {int(row['total_count'])}",
        axis=1
    )
    indicator_score = indicator_score.sort_values(by="ideology_score", ascending=False)

    return indicator_score[columns]


def calculate_total_score(final_df):
    indicator_score = make_indicator_score_table(final_df)
    if indicator_score.empty:
        return 0
    return indicator_score["ideology_score"].sum()


def make_summary_tables(final_df):
    if final_df.empty:
        return {}

    lesson_summary = (
        final_df
        .groupby("lesson", as_index=False)
        .agg(
            total_count=("final_count", "sum"),
            ideology_score=("final_weighted_score", "sum")
        )
        .sort_values(by="ideology_score", ascending=False)
    )

    lesson_module_summary = (
        final_df
        .groupby(["lesson", "module"], as_index=False)
        .agg(
            total_count=("final_count", "sum"),
            ideology_score=("final_weighted_score", "sum")
        )
        .sort_values(by=["lesson", "ideology_score"], ascending=[True, False])
    )

    indicator_summary = make_indicator_score_table(final_df)

    lesson_indicator_summary = (
        final_df
        .groupby(["lesson", "final_first_level", "final_second_level", "final_weight"], as_index=False)
        .agg(
            total_count=("final_count", "sum"),
            ideology_score=("final_weighted_score", "sum")
        )
        .sort_values(by=["lesson", "ideology_score"], ascending=[True, False])
    )

    presentation_distribution = pd.pivot_table(
        final_df,
        index=["final_first_level", "final_second_level"],
        columns="presentation",
        values="final_count",
        aggfunc="sum",
        fill_value=0
    ).reset_index()

    distribution_lesson_first = pd.pivot_table(
        final_df,
        index="lesson",
        columns="final_first_level",
        values="final_count",
        aggfunc="sum",
        fill_value=0
    ).reset_index()

    distribution_lesson_second = pd.pivot_table(
        final_df,
        index="lesson",
        columns="final_second_level",
        values="final_count",
        aggfunc="sum",
        fill_value=0
    ).reset_index()

    return {
        "每课思政度": lesson_summary,
        "每课各板块思政度": lesson_module_summary,
        "各指标总出现次数": indicator_summary,
        "每课各指标出现次数": lesson_indicator_summary,
        "显性隐性分布": presentation_distribution,
        "分布-每课一级指标": distribution_lesson_first,
        "分布-每课二级指标": distribution_lesson_second
    }


def make_overview_table(final_df):
    total_count = int(final_df["final_count"].sum()) if not final_df.empty else 0
    total_score = calculate_total_score(final_df)
    lesson_count = final_df["lesson"].nunique() if not final_df.empty else 0
    module_count = final_df[["lesson", "module"]].drop_duplicates().shape[0] if not final_df.empty else 0

    presentation_counts = (
        final_df["presentation"].value_counts().to_dict()
        if not final_df.empty and "presentation" in final_df.columns
        else {}
    )

    return pd.DataFrame(
        [
            {"指标": "识别条数", "数值": total_count},
            {"指标": "总得分", "数值": round(total_score, 3)},
            {"指标": "涉及课次", "数值": lesson_count},
            {"指标": "涉及课次-板块数", "数值": module_count},
            {"指标": "显性数量", "数值": int(presentation_counts.get("显性", 0))},
            {"指标": "隐性数量", "数值": int(presentation_counts.get("隐性", 0))},
        ]
    )


def show_static_bar_chart(data, title, value_label, color="#2f6ecb"):
    chart_df = pd.DataFrame(data).reset_index()
    chart_df.columns = ["name", "value"]
    chart_df = chart_df.dropna()

    if chart_df.empty:
        st.info(f"{title}暂无数据。")
        return

    chart_df["name"] = chart_df["name"].astype(str)
    chart_df["value"] = pd.to_numeric(chart_df["value"], errors="coerce").fillna(0)
    max_value = chart_df["value"].max()
    chart_df = chart_df.sort_values("value", ascending=False)

    rows = []
    for _, row in chart_df.iterrows():
        name = html.escape(row["name"])
        value = row["value"]
        width = 0 if max_value == 0 else value / max_value * 100
        label = f"{value:.3f}".rstrip("0").rstrip(".")

        rows.append(
            '<div class="bar-row">'
            f'<div class="bar-name" title="{name}">{name}</div>'
            '<div class="bar-track">'
            f'<div class="bar-fill" style="width: {width:.2f}%; background: {color};"></div>'
            '</div>'
            f'<div class="bar-value">{label}</div>'
            '</div>'
        )

    chart_height = max(150, min(460, 86 + len(chart_df) * 42))
    chart_html = (
        "<!doctype html>"
        "<html><head><meta charset='utf-8'>"
        "<style>"
        "body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#111827;}"
        ".static-chart{padding:12px 0 18px 0;}"
        ".chart-title{font-size:18px;font-weight:750;margin:0 0 2px 0;color:#111827;}"
        ".chart-subtitle{font-size:13px;color:#526071;margin-bottom:12px;}"
        ".bar-row{display:grid;grid-template-columns:minmax(120px,220px) 1fr 64px;align-items:center;gap:12px;min-height:34px;margin:8px 0;}"
        ".bar-name{font-size:14px;color:#2f3b4a;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}"
        ".bar-track{height:18px;background:#edf2f8;border-radius:4px;overflow:hidden;}"
        ".bar-fill{height:100%;border-radius:4px;}"
        ".bar-value{font-size:14px;color:#111827;text-align:right;font-variant-numeric:tabular-nums;}"
        "</style></head><body>"
        "<div class='static-chart'>"
        f"<div class='chart-title'>{html.escape(title)}</div>"
        f"<div class='chart-subtitle'>{html.escape(value_label)}</div>"
        f"{''.join(rows)}"
        "</div></body></html>"
    )
    components.html(chart_html, height=chart_height, scrolling=False)


def to_excel_bytes(detail_df, final_df, summary_tables):
    output = BytesIO()
    overview_df = make_overview_table(final_df)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        overview_df.to_excel(writer, index=False, sheet_name="总览")
        detail_df.to_excel(writer, index=False, sheet_name="网页修改表")
        final_df.to_excel(writer, index=False, sheet_name="最终分析明细")

        for sheet_name, table in summary_tables.items():
            table.to_excel(writer, index=False, sheet_name=sheet_name)

    output.seek(0)
    return output


# =========================
# 5. 上传 Excel
# =========================

show_upload_banner()

uploaded_file = st.file_uploader(
    "上传教材 Excel",
    type=["xlsx"],
    help="请上传 .xlsx 文件，至少包含课次、板块、文本三类信息。"
)

if uploaded_file is not None:
    uploaded_file_bytes = uploaded_file.getvalue()
    uploaded_file_fingerprint = hashlib.md5(uploaded_file_bytes).hexdigest()
    if st.session_state.get("uploaded_file_fingerprint") != uploaded_file_fingerprint:
        st.session_state["uploaded_file_fingerprint"] = uploaded_file_fingerprint
        st.session_state.pop("detail_df", None)
        st.session_state.pop("editor_v2", None)

    df_input = pd.read_excel(BytesIO(uploaded_file_bytes))
    df_input.columns = df_input.columns.astype(str).str.strip()

    step_divider("第一步：原始表格预览")
    section_note("平台会自动识别课次、板块、文本列。课次和板块中的空白单元格会按上一行自动补齐，适合教材目录式表格。")
    preview_df = localize_preview_columns(df_input.head(20))
    st.dataframe(
        preview_df,
        use_container_width=True,
        hide_index=True,
        row_height=42
    )

    lesson_col = find_column(df_input, ["第几课", "课次", "課次", "lesson"])
    module_col = find_column(df_input, ["板块", "模块", "栏目", "module"])
    text_col = find_column(df_input, ["文本", "内容", "原文", "text"])

    if lesson_col is None or module_col is None or text_col is None:
        st.error("Excel 必须包含课次、板块、文本三类列。可命名为：课次/lesson，板块/module，文本/text。")
        st.stop()

    st.success(f"已识别列：课次={lesson_col}，板块={module_col}，文本={text_col}")
    step_divider("下一步：AI 智能分析")
    section_note("点击“开始AI分析”后，系统会按 Excel 原始顺序读取文本。会话、阅读、课外拓展类板块只合并当前连续出现的同一语篇块，先整体提取主题关键词；整体有育人主题后，再按 Excel 中已经拆好的原始行逐句分析。其他板块仍逐行分析。过短文本、标题、页码、单独词语等会自动跳过。")

    analyze_button = st.button("开始AI分析", type="primary")

    if analyze_button:
        api_settings, api_error = validate_api_settings(api_key, base_url, model_name)
        if api_error:
            st.error(api_error)
            st.stop()

        client = OpenAI(
            api_key=api_settings["api_key"],
            base_url=api_settings["base_url"]
        )

        running_notice()

        df = df_input.copy()
        df[lesson_col] = df[lesson_col].ffill()
        df[module_col] = df[module_col].ffill()

        all_results = []
        analyzed_text_keys = set()
        discourse_text_keys = set()
        discourse_row_count = 0
        discourse_block_count = 0
        skipped_count = 0
        duplicate_count = 0
        success_count = 0
        failed_count = 0
        empty_result_count = 0
        skipped_rows = []
        duplicate_rows = []
        failure_messages = []
        progress_bar = st.progress(0)
        status_text = st.empty()

        total = len(df)

        i = 0
        while i < total:
            row = df.iloc[i]
            lesson = clean_text(row[lesson_col])
            module = clean_text(row[module_col])
            text = clean_text(row[text_col])

            progress_bar.progress((i + 1) / total)
            status_text.write(
                f"正在调用 DeepSeek 分析第 {i + 1}/{total} 条，请不要关闭页面或让电脑熄屏。"
            )

            if should_skip_text(text):
                skipped_count += 1
                skipped_rows.append({
                    "原表行号": i + 2,
                    "课次": lesson,
                    "板块": module,
                    "文本": text
                })
                i += 1
                continue

            if is_discourse_module(module):
                block_start = i
                block_texts = []

                while i < total:
                    block_row = df.iloc[i]
                    block_lesson = clean_text(block_row[lesson_col])
                    block_module = clean_text(block_row[module_col])
                    block_text = clean_text(block_row[text_col])

                    if block_lesson != lesson or block_module != module:
                        break

                    progress_bar.progress((i + 1) / total)

                    if should_skip_text(block_text):
                        skipped_count += 1
                        skipped_rows.append({
                            "原表行号": i + 2,
                            "课次": block_lesson,
                            "板块": block_module,
                            "文本": block_text
                        })
                        i += 1
                        continue

                    text_key = (block_lesson, block_module, normalize_text_for_dedup(block_text))
                    if text_key in discourse_text_keys:
                        duplicate_count += 1
                        duplicate_rows.append({
                            "原表行号": i + 2,
                            "课次": block_lesson,
                            "板块": block_module,
                            "文本": block_text
                        })
                        i += 1
                        continue

                    discourse_text_keys.add(text_key)
                    block_texts.append(block_text)
                    discourse_row_count += 1
                    i += 1

                if not block_texts:
                    continue

                discourse_block_count += 1
                status_text.write(
                    f"正在按整体语篇分析第 {block_start + 1} 行开始的连续语篇块：课次={lesson}，板块={module}。"
                )
                result, error, discourse_call_count, discourse_empty_count = analyze_discourse_texts(
                    client,
                    api_settings["model_name"],
                    lesson,
                    module,
                    block_texts,
                    sleep_time
                )
                if error is not None:
                    failed_count += 1
                    failure_messages.append(f"第 {block_start + 1} 行开始的整体语篇：课次={lesson}，板块={module}，原因={error}")
                    continue

                success_count += discourse_call_count
                if discourse_empty_count:
                    empty_result_count += discourse_empty_count
                elif not result:
                    empty_result_count += 1
                all_results.extend(result)
                continue

            text_key = (lesson, normalize_text_for_dedup(text))
            if text_key in analyzed_text_keys:
                duplicate_count += 1
                duplicate_rows.append({
                    "原表行号": i + 2,
                    "课次": lesson,
                    "板块": module,
                    "文本": text
                })
                i += 1
                continue
            analyzed_text_keys.add(text_key)

            result, error = analyze_one_text(client, api_settings["model_name"], lesson, module, text)
            if error is not None:
                failed_count += 1
                failure_messages.append(f"第 {i + 1} 条：课次={lesson}，板块={module}，原因={error}")
                i += 1
                continue

            success_count += 1
            if not result:
                empty_result_count += 1
            all_results.extend(result)

            time.sleep(sleep_time)
            i += 1

        detail_df = pd.DataFrame(all_results)

        if detail_df.empty:
            st.warning("AI 没有识别到课程思政元素。你仍然可以在下方使用“人工补充识别结果”新增记录。")
            detail_df = pd.DataFrame(columns=[
                "lesson",
                "module",
                "text",
                "first_level",
                "second_level",
                "presentation",
                "evidence",
                "reason",
                "count",
                "weight",
                "weighted_score",
                "人工确认",
                "人工修正一级指标",
                "人工修正指标",
                "备注",
                "是否删除",
                "人工补充"
            ])
        else:
            detail_df["text_norm"] = detail_df["text"].apply(normalize_text_for_dedup)
            detail_df = detail_df.drop_duplicates(
                subset=["lesson", "text_norm", "second_level"]
            )
            detail_df = detail_df.drop(columns=["text_norm"])

        st.session_state["detail_df"] = detail_df
        st.session_state.pop("editor_v2", None)

        st.info(
            f"分析统计：成功调用 {success_count} 条，未命中 {empty_result_count} 条，"
            f"跳过 {skipped_count} 条，重复跳过 {duplicate_count} 条，失败 {failed_count} 条。"
        )
        if discourse_block_count:
            st.caption(f"其中 {discourse_row_count} 行会话/阅读/课外拓展文本已按原始顺序合并为 {discourse_block_count} 个连续语篇块，先提取主题关键词，再按 Excel 原始行逐句分析。")
        if failure_messages:
            with st.expander("查看失败明细", expanded=False):
                for message in failure_messages[:20]:
                    st.write(message)
                if len(failure_messages) > 20:
                    st.caption(f"还有 {len(failure_messages) - 20} 条失败记录未显示。")
        if skipped_rows:
            with st.expander("查看规则跳过明细", expanded=False):
                st.dataframe(
                    pd.DataFrame(skipped_rows),
                    use_container_width=True,
                    hide_index=True,
                    row_height=42
                )
        if duplicate_rows:
            with st.expander("查看重复跳过明细", expanded=False):
                st.dataframe(
                    pd.DataFrame(duplicate_rows),
                    use_container_width=True,
                    hide_index=True,
                    row_height=42
                )

        st.success("AI分析完成，可以在下方修改表格。")


# =========================
# 6. 可编辑表格 + 实时统计
# =========================

if "detail_df" in st.session_state:
    step_divider("第三步：分析结果与人工修改")

    section_note("请重点复核 AI 识别的一级指标、二级指标、证据和原因。如果发现 AI 漏识别，可在下方“人工补充识别结果”中新增记录；补充后会立即参与总分、图表和导出。")
    st.caption("长文本会自动换行显示，表格也支持横向滚动。勾选“删除”后，该条不会参与统计。")

    detail_df_source = st.session_state["detail_df"].copy()
    if "人工修正指标" not in detail_df_source.columns:
        detail_df_source["人工修正指标"] = ""
    if "人工修正一级指标" not in detail_df_source.columns:
        detail_df_source["人工修正一级指标"] = ""

    with st.expander("人工补充识别结果", expanded=False):
        st.caption("用于补充 AI 没有识别到的思政元素。提交后会作为一条新记录加入下方复核表，并实时进入统计。")
        indicator_col1, indicator_col2 = st.columns(2)
        with indicator_col1:
            manual_first = st.selectbox(
                "修正一级指标（可选）",
                [""] + list(criteria.keys()),
                help="选择后，右侧二级指标只显示该一级指标下的选项；留空则显示全部二级指标。"
            )
        manual_second_options = (
            list(criteria[manual_first].keys())
            if manual_first in criteria
            else valid_indicators
        )
        with indicator_col2:
            manual_second = st.selectbox("修正二级指标", manual_second_options)

        with st.form("manual_add_form", clear_on_submit=True):
            form_col1, form_col2 = st.columns(2)
            with form_col1:
                manual_lesson = st.text_input("课次", placeholder="例如：第二册第一课")
                manual_module = st.text_input("板块", placeholder="例如：会话")
                manual_presentation = st.selectbox("显性/隐性", ["显性", "隐性", ""], index=0)
            with form_col2:
                manual_text = st.text_area("文本", height=90, placeholder="填写需要补充分析的教材文本")
                manual_evidence = st.text_area("文本依据", height=80, placeholder="可填写关键证据；留空时默认使用文本内容")
                manual_reason = st.text_area("判断原因", height=80, placeholder="说明为什么归入该指标")
            manual_note = st.text_input("备注", placeholder="可选")
            add_manual = st.form_submit_button("添加到分析结果", type="primary")

            if add_manual:
                if not clean_text(manual_lesson) or not clean_text(manual_module) or not clean_text(manual_text):
                    st.error("请至少填写课次、板块和文本。")
                elif result_dedup_key(manual_lesson, manual_text, manual_second) in {
                    row_dedup_key(row) for _, row in detail_df_source.iterrows()
                }:
                    st.warning("这条补充记录与已有结果的课次、文本和指标相同，已跳过，避免重复计分。")
                else:
                    manual_row = make_manual_result_row(
                        manual_lesson,
                        manual_module,
                        manual_text,
                        manual_first,
                        manual_second,
                        manual_presentation,
                        manual_evidence,
                        manual_reason,
                        manual_note
                    )
                    st.session_state["detail_df"] = pd.concat(
                        [detail_df_source, pd.DataFrame([manual_row])],
                        ignore_index=True
                    )
                    st.success("已添加人工补充记录，统计结果已更新。")
                    st.rerun()

    detail_df_source = st.session_state["detail_df"].copy()
    if "人工修正指标" not in detail_df_source.columns:
        detail_df_source["人工修正指标"] = ""
    if "人工修正一级指标" not in detail_df_source.columns:
        detail_df_source["人工修正一级指标"] = ""

    editor_columns = [
        "lesson",
        "module",
        "text",
        "first_level",
        "second_level",
        "presentation",
        "evidence",
        "reason",
        "人工修正一级指标",
        "人工修正指标",
        "备注",
        "是否删除"
    ]
    editor_columns = [col for col in editor_columns if col in detail_df_source.columns]
    if "fullscreen_editor" not in st.session_state:
        st.session_state["fullscreen_editor"] = False

    editor_mode_col1, editor_mode_col2 = st.columns(2)
    with editor_mode_col1:
        large_editor = st.toggle(
            "大表编辑模式",
            value=False,
            help="打开后表格区域会加高，适合集中复核较长文本和批量修改指标。"
        )
    with editor_mode_col2:
        fullscreen_editor = st.toggle(
            "全屏编辑模式",
            key="fullscreen_editor",
            help="打开后页面主内容区会拓宽到接近整屏，适合集中复核分析结果。"
        )

    fullscreen_button_col1, fullscreen_button_col2, fullscreen_button_spacer = st.columns([0.22, 0.22, 1])
    with fullscreen_button_col1:
        st.button(
            "进入满屏编辑",
            type="primary",
            on_click=enable_fullscreen_editor
        )
    with fullscreen_button_col2:
        st.button(
            "退出满屏编辑",
            type="primary",
            on_click=disable_fullscreen_editor
        )
    with fullscreen_button_spacer:
        st.empty()

    if fullscreen_editor:
        st.markdown(
            textwrap.dedent("""
            <style>
                header[data-testid="stHeader"],
                div[data-testid="stToolbar"],
                div[data-testid="stDecoration"],
                section[data-testid="stSidebar"],
                button[kind="header"] {
                    display: none !important;
                }
                div[data-testid="stAppViewContainer"] > .main,
                section[data-testid="stMain"],
                div[data-testid="stMain"],
                main {
                    margin-left: 0 !important;
                    padding-top: 0 !important;
                }
                .block-container {
                    max-width: 100vw !important;
                    padding: 0.65rem 1rem 1rem 1rem !important;
                    border-left: 0 !important;
                    border-right: 0 !important;
                    background: rgba(255, 255, 255, 0.30) !important;
                }
                div[data-testid="stDataFrame"],
                div[data-testid="stDataEditor"] {
                    border-radius: 0 !important;
                    box-shadow: 0 8px 24px rgba(17, 24, 39, 0.08) !important;
                }
            </style>
            """).strip(),
            unsafe_allow_html=True
        )

    if fullscreen_editor:
        editor_height = 1040
    elif large_editor:
        editor_height = 820
    else:
        editor_height = min(680, max(320, len(detail_df_source) * 96 + 120))

    editor_display_df = detail_df_source[editor_columns].copy()
    for wrap_col in ["text", "evidence", "reason"]:
        if wrap_col in editor_display_df.columns:
            editor_display_df[wrap_col] = editor_display_df[wrap_col].apply(wrap_cell_text)

    edited_view = st.data_editor(
        editor_display_df,
        use_container_width=True,
        num_rows="fixed",
        hide_index=True,
        height=editor_height,
        row_height=96,
        column_config={
            "lesson": st.column_config.TextColumn("课次", width="small"),
            "module": st.column_config.TextColumn("板块", width="small"),
            "text": st.column_config.TextColumn("文本", width="large"),
            "first_level": st.column_config.TextColumn("AI一级指标", width="small"),
            "second_level": st.column_config.TextColumn("AI二级指标", width="medium"),
            "presentation": st.column_config.SelectboxColumn(
                "显性/隐性",
                options=["显性", "隐性", ""],
                width="small"
            ),
            "evidence": st.column_config.TextColumn("文本依据", width="large"),
            "reason": st.column_config.TextColumn("判断原因", width="large"),
            "count": st.column_config.NumberColumn("次数", width="small"),
            "weight": st.column_config.NumberColumn("权重", format="%.3f", width="small"),
            "weighted_score": st.column_config.NumberColumn("原始得分", format="%.3f", width="small"),
            "人工修正一级指标": st.column_config.SelectboxColumn(
                "修正一级指标",
                options=[""] + list(criteria.keys()),
                width="medium",
                help="通常留空即可。留空时，一级指标会根据修正二级指标自动匹配。"
            ),
            "人工修正指标": st.column_config.SelectboxColumn(
                "修正二级指标",
                options=[""] + valid_indicators,
                width="medium"
            ),
            "是否删除": st.column_config.CheckboxColumn(
                "删除",
                width="small"
            ),
            "备注": st.column_config.TextColumn("备注", width="medium")
        },
        disabled=[
            "lesson",
            "module",
            "text",
            "first_level",
            "second_level",
            "evidence",
            "reason"
        ],
        key="editor_v2"
    )

    edited_df = detail_df_source.copy()
    for editable_col in ["presentation", "人工修正一级指标", "人工修正指标", "备注", "是否删除"]:
        if editable_col in edited_view.columns:
            edited_df[editable_col] = edited_view[editable_col]
    st.session_state["detail_df"] = edited_df

    final_df = recalc_columns(edited_df)
    summary_tables = make_summary_tables(final_df)

    step_divider("第四步：实时总览")

    if final_df.empty:
        st.warning("当前没有可统计的数据。可能全部被删除了。")
    else:
        col1, col2, col3 = st.columns(3)
        total_score = calculate_total_score(final_df)

        col1.metric("识别条数", int(final_df["final_count"].sum()))
        col2.metric("总体思政度", round(total_score, 3))
        col3.metric("涉及课次", final_df["lesson"].nunique())

        section_note("总体思政度 = Σ（二级指标权重 × 该二级指标出现次数）。人工修正指标或删除记录后，下面的分数、明细、图表和导出文件都会同步更新。")

        st.subheader("二级指标得分明细")
        st.dataframe(
            format_score_table(summary_tables["各指标总出现次数"]),
            use_container_width=True,
            hide_index=True,
            row_height=42,
            column_config={
                "一级指标": st.column_config.TextColumn("一级指标", width="medium"),
                "二级指标": st.column_config.TextColumn("二级指标", width="medium"),
                "权重": st.column_config.NumberColumn("权重", format="%.3f", width="small"),
                "出现次数": st.column_config.NumberColumn("出现次数", width="small"),
                "计算公式": st.column_config.TextColumn("计算公式", width="medium"),
                "指标得分": st.column_config.NumberColumn("指标得分", format="%.3f", width="small"),
            }
        )

        with st.expander("展开/收起图表统计", expanded=False):
            show_static_bar_chart(
                summary_tables["每课思政度"].set_index("lesson")["ideology_score"],
                "每课思政度",
                "得分",
                color="#1f5fbf"
            )

            show_static_bar_chart(
                summary_tables["各指标总出现次数"].set_index("final_second_level")["ideology_score"],
                "二级指标得分排行",
                "得分",
                color="#123a73"
            )

            first_scores = (
                final_df
                .groupby("final_first_level")["final_weighted_score"]
                .sum()
                .sort_values(ascending=False)
            )
            show_static_bar_chart(
                first_scores,
                "一级指标得分",
                "得分",
                color="#1f5fbf"
            )

            first_counts = final_df["final_first_level"].value_counts()
            show_static_bar_chart(
                first_counts,
                "一级指标分布",
                "出现次数",
                color="#2f9e68"
            )

            lesson_counts = final_df.groupby("lesson")["final_count"].sum().sort_values(ascending=False)
            show_static_bar_chart(
                lesson_counts,
                "每课识别条数",
                "出现次数",
                color="#2f9e68"
            )

            module_counts = final_df["module"].value_counts()
            show_static_bar_chart(
                module_counts,
                "板块分布",
                "出现次数",
                color="#17613e"
            )

            if "presentation" in final_df.columns:
                show_static_bar_chart(
                    final_df["presentation"].value_counts(),
                    "显性/隐性分布",
                    "出现次数",
                    color="#123a73"
                )

        excel_bytes = to_excel_bytes(
            edited_df,
            final_df,
            summary_tables
        )

        st.download_button(
            label="下载修改完成表格 Excel",
            data=excel_bytes,
            file_name="课程思政分析结果_网页修改版.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
