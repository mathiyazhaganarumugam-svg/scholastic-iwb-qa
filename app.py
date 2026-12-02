import streamlit as st
import os
import re
import time
import csv
import io
import zipfile
import tempfile
from datetime import datetime
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

st.set_page_config(
    page_title="QA Studio | Scholastic IWB Validator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Modern Dark Glassmorphism & Bento SaaS CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

    .stApp {
        background: radial-gradient(circle at 15% 10%, #131b2e 0%, #090d16 55%, #06080f 100%);
        color: #f1f5f9;
        font-family: 'Inter', sans-serif;
    }
    #MainMenu, footer, header {visibility: hidden;}
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 3rem !important;
        max-width: 1280px !important;
    }

    .hero-bar {
        background: rgba(17, 24, 39, 0.72);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(99, 102, 241, 0.28);
        border-radius: 16px;
        padding: 20px 28px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 22px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255,255,255,0.08);
    }
    .brand-group {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .brand-logo {
        background: linear-gradient(135deg, #6366f1 0%, #06b6d4 100%);
        width: 44px;
        height: 44px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        box-shadow: 0 0 20px rgba(99, 102, 241, 0.5);
    }
    .brand-title {
        font-size: 21px;
        font-weight: 800;
        letter-spacing: -0.4px;
        background: linear-gradient(90deg, #ffffff 0%, #cbd5e1 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .brand-sub {
        font-size: 12.5px;
        color: #94a3b8;
        margin: 2px 0 0 0;
    }
    .live-pill {
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(16, 185, 129, 0.4);
        color: #34d399;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .pulse-dot {
        width: 8px;
        height: 8px;
        background: #10b981;
        border-radius: 50%;
        box-shadow: 0 0 10px #10b981;
    }

    .bento-card {
        background: rgba(15, 23, 42, 0.65);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 16px 20px;
        margin-top: 10px;
        transition: all 0.2s ease;
    }
    .bento-card:hover {
        border-color: rgba(99, 102, 241, 0.45);
    }
    .file-chip {
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .chip-left {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .ext-tag-pdf {
        background: rgba(244, 63, 94, 0.18);
        border: 1px solid rgba(244, 63, 94, 0.45);
        color: #fb7185;
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        font-size: 11px;
        padding: 6px 10px;
        border-radius: 8px;
    }
    .ext-tag-zip {
        background: rgba(6, 182, 212, 0.18);
        border: 1px solid rgba(6, 182, 212, 0.45);
        color: #22d3ee;
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        font-size: 11px;
        padding: 6px 10px;
        border-radius: 8px;
    }
    .chip-name {
        font-size: 13.5px;
        font-weight: 600;
        color: #f8fafc;
    }
    .chip-meta {
        font-size: 11.5px;
        color: #94a3b8;
        font-family: 'JetBrains Mono', monospace;
    }
    .ready-badge {
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
    }

    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 14px;
        margin: 18px 0;
    }
    .kpi-tile {
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(148, 163, 184, 0.15);
        border-radius: 14px;
        padding: 16px 18px;
    }
    .kpi-label {
        font-size: 11.5px;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #94a3b8;
        font-weight: 600;
    }
    .kpi-val {
        font-size: 24px;
        font-weight: 800;
        margin-top: 4px;
        font-family: 'JetBrains Mono', monospace;
    }

    .pipeline-box {
        background: rgba(11, 17, 30, 0.85);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 14px;
        padding: 14px 18px;
        margin-top: 12px;
    }
    .pipe-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 14px;
        border-radius: 10px;
        margin-bottom: 6px;
        font-size: 13px;
        background: rgba(255, 255, 255, 0.02);
    }
    .pipe-row-active {
        background: linear-gradient(90deg, rgba(99, 102, 241, 0.18) 0%, rgba(6, 182, 212, 0.08) 100%);
        border: 1px solid rgba(99, 102, 241, 0.4);
    }
    .badge-done {
        color: #34d399;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        font-weight: 600;
    }
    .badge-run {
        color: #38bdf8;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        font-weight: 600;
    }
    .badge-wait {
        color: #64748b;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
    }

    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #6366f1 0%, #3b82f6 50%, #06b6d4 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.55rem 1.2rem !important;
        box-shadow: 0 4px 18px rgba(99, 102, 241, 0.4) !important;
        transition: transform 0.15s ease !important;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 24px rgba(6, 182, 212, 0.5) !important;
    }
</style>
""", unsafe_allow_html=True)

# Session State Initialization
if "qa_results" not in st.session_state:
    st.session_state.qa_results = None
if "last_run_meta" not in st.session_state:
    st.session_state.last_run_meta = None
if "check_options" not in st.session_state:
    st.session_state.check_options = {
        "pagination": True,
        "toc": True,
        "alt_text": True,
        "functionality": True,
        "nvda": True
    }

# Hero Header Bar
st.markdown("""
<div class="hero-bar">
    <div class="brand-group">
        <div class="brand-logo">⚡</div>
        <div>
            <div class="brand-title">Scholastic IWB QA Studio</div>
            <div class="brand-sub">Automated EPUB3 & Interactive Whiteboard Compliance Engine</div>
        </div>
    </div>
    <div class="live-pill">
        <span class="pulse-dot"></span>
        <span>ENGINE READY</span>
    </div>
</div>
""", unsafe_allow_html=True)

def format_size(bytes_val):
    return f"{bytes_val / (1024 * 1024):.2f} MB"

def render_pipeline(steps_state):
    html = '<div class="pipeline-box">'
    for title, status in steps_state:
        if status == "DONE":
            icon = "✅"
            badge = '<span class="badge-done">COMPLETED</span>'
            cls = "pipe-row"
        elif status == "RUNNING":
            icon = "⚡"
            badge = '<span class="badge-run">RUNNING...</span>'
            cls = "pipe-row pipe-row-active"
        else:
            icon = "⏳"
            badge = '<span class="badge-wait">QUEUED</span>'
            cls = "pipe-row"
        html += f"""
        <div class="{cls}">
            <div style="display:flex; align-items:center; gap:10px; color:#e2e8f0; font-weight:500;">
                <span>{icon}</span>
                <span>{title}</span>
            </div>
            <div>{badge}</div>
        </div>
        """
    html += '</div>'
    return html

def generate_csv_report(issues):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["Category", "Severity", "File", "Element / Reference", "Description"])
    writer.writeheader()
    if issues:
        writer.writerows(issues)
    else:
        writer.writerow({
            "Category": "All Checks",
            "Severity": "PASS",
            "File": "All Files",
            "Element / Reference": "-",
            "Description": "Zero defects detected."
        })
    return output.getvalue().encode("utf-8")

def safe_trigger_click(locator_el):
    """Clicks element safely even if zero-sized or inside scrollable container without crashing."""
    try:
        locator_el.click(force=True, timeout=2000)
        return True, None
    except Exception:
        try:
            locator_el.dispatch_event("click", timeout=2000)
            return True, None
        except Exception as e2:
            return False, str(e2).splitlines()[0]

# Modern Horizontal Navigation Tabs
tab_studio, tab_inspector, tab_rules = st.tabs([
    "🚀 Validation Studio",
    "🔍 Audit Inspector & Reports",
    "⚙️ Rule Engine"
])

# =====================================================================
# TAB 1: VALIDATION STUDIO
# =====================================================================
with tab_studio:
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("##### 1. Source Reference (Input PDF)")
        pdf_file = st.file_uploader("Upload Input PDF (Optional)", type=["pdf"], label_visibility="collapsed")
        if pdf_file:
            st.markdown(f"""
            <div class="bento-card">
                <div class="file-chip">
                    <div class="chip-left">
                        <span class="ext-tag-pdf">PDF</span>
                        <div>
                            <div class="chip-name">{pdf_file.name}</div>
                            <div class="chip-meta">{format_size(pdf_file.size)}</div>
                        </div>
                    </div>
                    <span class="ready-badge">ATTACHED</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with col2:
        st.markdown("##### 2. Deliverable Package (.EPUB / .ZIP)")
        output_file = st.file_uploader("Upload Output EPUB or ZIP", type=["epub", "zip"], label_visibility="collapsed")
        if output_file:
            st.markdown(f"""
            <div class="bento-card">
                <div class="file-chip">
                    <div class="chip-left">
                        <span class="ext-tag-zip">EPUB / ZIP</span>
                        <div>
                            <div class="chip-name">{output_file.name}</div>
                            <div class="chip-meta">{format_size(output_file.size)}</div>
                        </div>
                    </div>
                    <span class="ready-badge">READY</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.write("")
    action_col1, action_col2 = st.columns([2, 6])
    run_clicked = action_col1.button("⚡ Execute QA Suite", type="primary", use_container_width=True)

    if run_clicked:
        if not output_file:
            st.error("Please upload a deliverable (.epub or .zip) file before executing the QA suite.")
        else:
            start_ts = time.time()
            started_str = datetime.now().strftime("%d %b %Y • %H:%M:%S")

            live_header = st.empty()
            progress_bar = st.progress(0.0)
            pipeline_box = st.empty()

            steps = [
                ["Package Extraction & Pagination Parity Check", "QUEUED"],
                ["Table of Contents (TOC) & Anchor Integrity", "QUEUED"],
                ["Image Alt-Text & Semantic Accessibility Scan", "QUEUED"],
                ["Interactive Click-to-Reveal Engine (Page, Question, Option)", "QUEUED"],
                ["NVDA Screen Reader Keyboard & ARIA Audit", "QUEUED"],
                ["Compiling Structured Defect Report", "QUEUED"]
            ]

            def sync_progress(active_idx, pct, current_note):
                elapsed = time.time() - start_ts
                for i in range(len(steps)):
                    if i < active_idx:
                        steps[i][1] = "DONE"
                    elif i == active_idx:
                        steps[i][1] = "RUNNING"
                    else:
                        steps[i][1] = "QUEUED"

                live_header.markdown(f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0;">
                    <span style="color:#38bdf8; font-weight:600; font-size:13.5px;">⚡ {current_note}</span>
                    <span style="font-family:'JetBrains Mono', monospace; color:#cbd5e1; font-size:13px;">
                        {int(pct*100)}% &nbsp;|&nbsp; ⏱️ {elapsed:.2f}s
                    </span>
                </div>
                """, unsafe_allow_html=True)
                progress_bar.progress(min(pct, 1.0))
                pipeline_box.markdown(render_pipeline(steps), unsafe_allow_html=True)

            logs = {"static": [], "func": [], "pass": 0, "error": 0, "warning": 0, "issues": []}

            def log_defect(category, severity, file_name, element_id, description):
                logs["issues"].append({
                    "Category": category,
                    "Severity": severity,
                    "File": file_name,
                    "Element / Reference": element_id,
                    "Description": description
                })

            with tempfile.TemporaryDirectory() as tmpdir:
                pdf_path = None
                if pdf_file:
                    pdf_path = os.path.join(tmpdir, "input.pdf")
                    with open(pdf_path, "wb") as f:
                        f.write(pdf_file.read())

                out_path = os.path.join(tmpdir, output_file.name)
                with open(out_path, "wb") as f:
                    f.write(output_file.read())

                extract_dir = os.path.join(tmpdir, "extracted")
                with zipfile.ZipFile(out_path, 'r') as z:
                    z.extractall(extract_dir)

                # Step 0: Pagination
                sync_progress(0, 0.12, "Extracting archive & verifying pagination parity...")
                xhtml_files, toc_files = [], []
                for root, dirs, files in os.walk(extract_dir):
                    for file in files:
                        full_path = os.path.join(root, file)
                        if file.endswith('.xhtml') and 'toc' not in file.lower() and 'nav' not in file.lower():
                            xhtml_files.append(full_path)
                        if 'toc' in file.lower() or file.endswith('.ncx') or 'nav' in file.lower():
                            toc_files.append(full_path)

                xhtml_files.sort()
                logs["static"].append(f"ℹ️ **Total Output XHTML Pages:** `{len(xhtml_files)}`")

                if pdf_path and st.session_state.check_options["pagination"]:
                    pdf_doc = fitz.open(pdf_path)
                    pdf_pages = len(pdf_doc)
                    logs["static"].append(f"ℹ️ **Input PDF Pages:** `{pdf_pages}`")
                    if pdf_pages != len(xhtml_files):
                        msg = f"Page count mismatch: Input PDF has {pdf_pages} pages, Output has {len(xhtml_files)} XHTML files."
                        logs["static"].append(f"❌ **[PAGINATION ERROR]** {msg}")
                        log_defect("Pagination", "ERROR", "Package Root", "Page Count", msg)
                        logs["error"] += 1
                    else:
                        logs["static"].append("✅ **[PASS]** Pagination count matches Input PDF.")
                        logs["pass"] += 1

                # Step 1: TOC
                sync_progress(1, 0.26, "Validating TOC hierarchy & internal anchor links...")
                if st.session_state.check_options["toc"]:
                    if not toc_files:
                        msg = "No TOC file (toc.ncx / nav.xhtml) found in package."
                        logs["static"].append(f"❌ **[TOC ERROR]** {msg}")
                        log_defect("TOC", "ERROR", "Package Root", "TOC File", msg)
                        logs["error"] += 1
                    else:
                        for toc_path in toc_files:
                            toc_name = os.path.basename(toc_path)
                            with open(toc_path, 'r', encoding='utf-8') as f:
                                toc_soup = BeautifulSoup(f.read(), 'lxml')
                                links = toc_soup.find_all('a') or toc_soup.find_all('content')
                                for link in links:
                                    href = link.get('href') or link.get('src')
                                    if href:
                                        target_file = href.split('#')[0]
                                        target_id = href.split('#')[1] if '#' in href else None
                                        target_path = os.path.normpath(os.path.join(os.path.dirname(toc_path), target_file))
                                        if not os.path.exists(target_path):
                                            msg = f"Broken file link '{href}'."
                                            logs["static"].append(f"❌ **[TOC ERROR]** `{toc_name}`: {msg}")
                                            log_defect("TOC", "ERROR", toc_name, href, msg)
                                            logs["error"] += 1
                                        elif target_id:
                                            with open(target_path, 'r', encoding='utf-8') as tf:
                                                if f'id="{target_id}"' not in tf.read():
                                                    msg = f"Broken anchor ID '#{target_id}' in '{target_file}'."
                                                    logs["static"].append(f"❌ **[TOC ERROR]** `{toc_name}`: {msg}")
                                                    log_defect("TOC", "ERROR", toc_name, href, msg)
                                                    logs["error"] += 1
                        logs["static"].append("✅ **[PASS]** TOC navigation links validated.")
                        logs["pass"] += 1

                # Step 2: Alt Text & Footer Markers
                sync_progress(2, 0.42, "Scanning image alt-text attributes & page break markers...")
                for html_path in xhtml_files:
                    filename = os.path.basename(html_path)
                    with open(html_path, 'r', encoding='utf-8') as f:
                        soup = BeautifulSoup(f.read(), 'lxml')
                        if st.session_state.check_options["pagination"]:
                            footer_pg = soup.find('footer')
                            pg_trigger = footer_pg.find(attrs={"qNum": re.compile(r"^pg_\d+$")}) if footer_pg else None
                            if not pg_trigger:
                                msg = "Footer Page Number trigger (qNum='pg_X') is missing."
                                logs["static"].append(f"⚠️ **[PAGINATION WARNING]** `{filename}`: {msg}")
                                log_defect("Pagination", "WARNING", filename, "footer > qNum", msg)
                                logs["warning"] += 1

                        if st.session_state.check_options["alt_text"]:
                            for img in soup.find_all('img'):
                                alt = img.get('alt')
                                src = img.get('src', 'unknown')
                                role = img.get('role', '')
                                if alt is None:
                                    msg = f"Missing 'alt' attribute for image '{src}'."
                                    logs["static"].append(f"❌ **[ALT ERROR]** `{filename}`: {msg}")
                                    log_defect("Alt Text", "ERROR", filename, src, msg)
                                    logs["error"] += 1
                                elif alt.strip() == "" and role not in ['presentation', 'none']:
                                    msg = f"Empty 'alt' attribute for image '{src}'."
                                    logs["static"].append(f"⚠️ **[ALT WARNING]** `{filename}`: {msg}")
                                    log_defect("Alt Text", "WARNING", filename, src, msg)
                                    logs["warning"] += 1

                # Step 3 & 4: Interactive Functionality & NVDA
                if st.session_state.check_options["functionality"] or st.session_state.check_options["nvda"]:
                    with sync_playwright() as p:
                        chromium_path = "/usr/bin/chromium" if os.path.exists("/usr/bin/chromium") else None
                        browser = p.chromium.launch(
                            executable_path=chromium_path,
                            headless=True,
                            args=["--no-sandbox", "--disable-dev-shm-usage"]
                        )
                        page = browser.new_page()

                        for idx, html_path in enumerate(xhtml_files):
                            filename = os.path.basename(html_path)
                            pct = 0.45 + (0.45 * ((idx + 1) / max(len(xhtml_files), 1)))
                            active_step = 4 if pct > 0.70 else 3
                            sync_progress(active_step, pct, f"Auditing interactive triggers & NVDA ARIA states on {filename} ({idx+1}/{len(xhtml_files)})...")

                            file_url = f"file:///{os.path.abspath(html_path).replace(os.sep, '/')}"
                            page.goto(file_url, wait_until="domcontentloaded")
                            page.wait_for_timeout(150)

                            qnum_count = page.locator("[qNum]").count()
                            ans_count = page.locator("[ansBlock]").count()
                            if qnum_count == 0 and ans_count == 0:
                                continue

                            logs["func"].append(f"#### 📄 `{filename}` — Triggers: `{qnum_count}` | Answer Blocks: `{ans_count}`")

                            for i in range(qnum_count):
                                page.reload(wait_until="domcontentloaded")
                                page.wait_for_timeout(100)
                                el = page.locator("[qNum]").nth(i)
                                q_val = el.get_attribute("qNum") or f"qNum_{i}"
                                label = (el.inner_text() or "").strip().replace('\n', ' ') or q_val

                                if re.match(r"^pg_\d+$", q_val):
                                    t_type, expected_prefix = "PAGE NUMBER", f"{q_val}_"
                                elif "#" in q_val:
                                    t_type, expected_prefix = "OPTION NUMBER", q_val
                                else:
                                    t_type, expected_prefix = "QUESTION NUMBER", q_val

                                if st.session_state.check_options["nvda"] and el.get_attribute("tabindex") == "-1":
                                    msg = f"[{t_type}] '{label}' ({q_val}) has tabindex='-1' (Unreachable via NVDA Tab key)."
                                    logs["func"].append(f"❌ **[NVDA ERROR]** {msg}")
                                    log_defect("NVDA Accessibility", "ERROR", filename, q_val, msg)
                                    logs["error"] += 1

                                if st.session_state.check_options["functionality"]:
                                    clicked, click_err = safe_trigger_click(el)
                                    if not clicked:
                                        msg = f"[{t_type}] '{label}' ({q_val}) could not be clicked ({click_err})."
                                        logs["func"].append(f"❌ **[FUNC ERROR]** {msg}")
                                        log_defect("Functionality", "ERROR", filename, q_val, msg)
                                        logs["error"] += 1
                                        continue

                                    page.wait_for_timeout(100)
                                    new_exp = el.get_attribute("aria-expanded")
                                    matching_ans = page.locator(f"[ansBlock^='{expected_prefix}']")
                                    match_count = matching_ans.count()
                                    revealed = sum(
                                        1 for j in range(match_count)
                                        if "student-hide" not in (matching_ans.nth(j).get_attribute("class") or "")
                                        or matching_ans.nth(j).get_attribute("aria-pressed") == "true"
                                    )

                                    if match_count > 0 and revealed == match_count and new_exp == "true":
                                        logs["func"].append(f"✅ **[PASS]** [{t_type}] `{label}` (`{q_val}`) -> Revealed `{revealed}/{match_count}` answers.")
                                        logs["pass"] += 1
                                    else:
                                        msg = f"[{t_type}] '{label}' ({q_val}) -> aria-expanded='{new_exp}', Revealed {revealed}/{match_count} answers."
                                        logs["func"].append(f"❌ **[FUNC ERROR]** {msg}")
                                        log_defect("Functionality", "ERROR", filename, q_val, msg)
                                        logs["error"] += 1

                            page.reload(wait_until="domcontentloaded")
                            page.wait_for_timeout(100)
                            ans_blocks = page.locator("[ansBlock]")
                            for i in range(ans_blocks.count()):
                                ans_el = ans_blocks.nth(i)
                                ans_id = ans_el.get_attribute("ansBlock") or f"ansBlock_{i}"
                                if st.session_state.check_options["nvda"] and ans_el.get_attribute("tabindex") == "-1":
                                    msg = f"[ANSWER BOX] '{ans_id}' has tabindex='-1' (Unreachable via NVDA Tab key)."
                                    logs["func"].append(f"❌ **[NVDA ERROR]** {msg}")
                                    log_defect("NVDA Accessibility", "ERROR", filename, ans_id, msg)
                                    logs["error"] += 1

                                if st.session_state.check_options["functionality"]:
                                    clicked, click_err = safe_trigger_click(ans_el)
                                    if not clicked:
                                        msg = f"[ANSWER BOX] '{ans_id}' click interaction failed ({click_err})."
                                        logs["func"].append(f"❌ **[FUNC ERROR]** {msg}")
                                        log_defect("Functionality", "ERROR", filename, ans_id, msg)
                                        logs["error"] += 1
                                        continue

                                    page.wait_for_timeout(80)
                                    pressed = ans_el.get_attribute("aria-pressed")
                                    cls = ans_el.get_attribute("class") or ""
                                    sr_text = ans_el.locator(".text-hidden").inner_text().strip() if ans_el.locator(".text-hidden").count() > 0 else ""

                                    if pressed == "true" or "student-hide" not in cls:
                                        logs["func"].append(f"✅ **[PASS]** [ANSWER BOX] `{ans_id}` -> Visible | NVDA reads: `{sr_text}`")
                                        logs["pass"] += 1
                                    else:
                                        msg = f"[ANSWER BOX] '{ans_id}' clicked, but answer content remained hidden."
                                        logs["func"].append(f"❌ **[FUNC ERROR]** {msg}")
                                        log_defect("Functionality", "ERROR", filename, ans_id, msg)
                                        logs["error"] += 1

                        browser.close()

                # Step 5: Report Generation
                sync_progress(5, 0.96, "Finalizing CSV defect report...")
                time.sleep(0.25)
                total_duration = time.time() - start_ts

                for s in steps:
                    s[1] = "DONE"
                progress_bar.progress(1.0)
                live_header.markdown(f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0;">
                    <span style="color:#34d399; font-weight:700; font-size:14px;">✅ QA Suite Completed Successfully</span>
                    <span style="font-family:'JetBrains Mono', monospace; color:#34d399; font-size:13px;">
                        100% &nbsp;|&nbsp; ⏱️ Total Time: {total_duration:.2f}s
                    </span>
                </div>
                """, unsafe_allow_html=True)
                pipeline_box.markdown(render_pipeline(steps), unsafe_allow_html=True)

                st.session_state.qa_results = logs
                st.session_state.last_run_meta = {
                    "file_name": output_file.name,
                    "started_at": started_str,
                    "duration": f"{total_duration:.2f}s"
                }

    # Display Bento KPI Summary & Instant Download
    if st.session_state.qa_results:
        res = st.session_state.qa_results
        meta = st.session_state.last_run_meta

        st.markdown(f"""
        <div class="kpi-grid">
            <div class="kpi-tile">
                <div class="kpi-label">Passed Checks</div>
                <div class="kpi-val" style="color:#34d399;">{res['pass']}</div>
            </div>
            <div class="kpi-tile">
                <div class="kpi-label">Critical Errors</div>
                <div class="kpi-val" style="color:#fb7185;">{res['error']}</div>
            </div>
            <div class="kpi-tile">
                <div class="kpi-label">Warnings</div>
                <div class="kpi-val" style="color:#fbbf24;">{res['warning']}</div>
            </div>
            <div class="kpi-tile">
                <div class="kpi-label">Execution Time</div>
                <div class="kpi-val" style="color:#38bdf8;">{meta['duration']}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        csv_bytes = generate_csv_report(res["issues"])
        st.download_button(
            label="📥 Download Full Error Report (CSV)",
            data=csv_bytes,
            file_name=f"QA_Report_{os.path.splitext(meta['file_name'])[0]}.csv",
            mime="text/csv",
            type="primary"
        )

# =====================================================================
# TAB 2: AUDIT INSPECTOR & REPORTS
# =====================================================================
with tab_inspector:
    if not st.session_state.qa_results:
        st.info("No audit logs available yet. Execute a validation run in the **Validation Studio** tab first.")
    else:
        res = st.session_state.qa_results
        meta = st.session_state.last_run_meta
        st.markdown(f"**Target Package:** `{meta['file_name']}` &nbsp;|&nbsp; **Timestamp:** `{meta['started_at']}` &nbsp;|&nbsp; **Duration:** `{meta['duration']}`")

        sub1, sub2, sub3 = st.tabs([
            "🚨 Defect Matrix",
            "📑 Pagination, TOC & Alt-Text",
            "🖱️ Interactive & NVDA Logs"
        ])
        with sub1:
            if res["issues"]:
                st.dataframe(res["issues"], use_container_width=True)
            else:
                st.success("Zero errors or warnings found.")
        with sub2:
            for line in res["static"]:
                st.markdown(line)
        with sub3:
            for line in res["func"]:
                st.markdown(line)

# =====================================================================
# TAB 3: RULE ENGINE
# =====================================================================
with tab_rules:
    st.markdown("#### Configure Active Validation Modules")
    st.session_state.check_options["pagination"] = st.toggle("Pagination Parity & Footer Page Triggers", value=st.session_state.check_options["pagination"])
    st.session_state.check_options["toc"] = st.toggle("Table of Contents (TOC) Links & Anchor IDs", value=st.session_state.check_options["toc"])
    st.session_state.check_options["alt_text"] = st.toggle("Image Alt-Text & Decorative Role Compliance", value=st.session_state.check_options["alt_text"])
    st.session_state.check_options["functionality"] = st.toggle("Click-to-Reveal Functionality (Page, Question, Option)", value=st.session_state.check_options["functionality"])
    st.session_state.check_options["nvda"] = st.toggle("NVDA Screen Reader Keyboard Focus & ARIA Audit", value=st.session_state.check_options["nvda"])
