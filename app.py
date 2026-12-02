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

# Page Config
st.set_page_config(
    page_title="Hurix QA Tool | EPUB Validation",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS to match the exact Hurix QA Tool UI Design
st.markdown("""
<style>
    /* Hide default Streamlit header/footer */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .block-container {
        padding-top: 0rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        max-width: 100% !important;
    }

    /* Top Blue Header Bar */
    .top-navbar {
        background: linear-gradient(90deg, #0d47a1 0%, #1565c0 100%);
        color: white;
        padding: 14px 24px;
        border-radius: 8px 8px 0 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 18px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.12);
    }
    .top-navbar-title {
        font-size: 19px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .top-navbar-divider {
        opacity: 0.4;
        font-weight: 300;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #f4f7fb;
        border-right: 1px solid #dce4ef;
    }

    /* Main Title Banner */
    .validation-header {
        display: flex;
        align-items: center;
        gap: 16px;
        margin-bottom: 18px;
    }
    .check-badge {
        background-color: #1565c0;
        color: white;
        width: 46px;
        height: 46px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        font-weight: bold;
        box-shadow: 0 3px 8px rgba(21,101,192,0.25);
    }
    .validation-title {
        font-size: 24px;
        font-weight: 700;
        color: #1a2332;
        margin: 0;
        line-height: 1.2;
    }
    .validation-subtitle {
        font-size: 13.5px;
        color: #5a687c;
        margin: 2px 0 0 0;
    }

    /* File Cards */
    .file-card {
        background: #ffffff;
        border: 1px solid #dce4ef;
        border-radius: 8px;
        padding: 14px 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .file-info-left {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .file-badge-pdf {
        background: #e53935;
        color: white;
        font-weight: 700;
        font-size: 12px;
        padding: 10px 8px;
        border-radius: 6px;
        text-align: center;
        min-width: 42px;
    }
    .file-badge-zip {
        background: #7e57c2;
        color: white;
        font-weight: 700;
        font-size: 12px;
        padding: 10px 8px;
        border-radius: 6px;
        text-align: center;
        min-width: 42px;
    }
    .file-label {
        font-size: 12px;
        font-weight: 700;
        color: #1e293b;
    }
    .file-name {
        font-size: 13.5px;
        color: #334155;
        font-weight: 500;
    }
    .file-size {
        font-size: 11.5px;
        color: #64748b;
    }
    .green-tick {
        background: #2e7d32;
        color: white;
        border-radius: 50%;
        width: 22px;
        height: 22px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        font-weight: bold;
    }

    /* 4-Column Metadata Strip */
    .meta-strip {
        background: #f8fafd;
        border: 1px solid #dce4ef;
        border-radius: 8px;
        padding: 12px 18px;
        margin: 14px 0 18px 0;
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
    }
    .meta-item {
        display: flex;
        align-items: center;
        gap: 10px;
        border-right: 1px solid #e2e8f0;
        padding-right: 10px;
    }
    .meta-item:last-child {
        border-right: none;
    }
    .meta-icon {
        font-size: 20px;
        color: #1565c0;
    }
    .meta-label {
        font-size: 11.5px;
        color: #64748b;
    }
    .meta-value {
        font-size: 13.5px;
        font-weight: 600;
        color: #1e293b;
    }

    /* Step Checklist Rows */
    .step-container {
        border: 1px solid #dce4ef;
        border-radius: 8px;
        overflow: hidden;
        margin-top: 12px;
        background: white;
    }
    .step-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 11px 18px;
        border-bottom: 1px solid #edf2f7;
        font-size: 13.5px;
    }
    .step-row:last-child {
        border-bottom: none;
    }
    .step-row-active {
        background-color: #eef5ff;
        font-weight: 600;
    }
    .step-left {
        display: flex;
        align-items: center;
        gap: 12px;
        color: #1e293b;
    }
    .status-completed {
        color: #2e7d32;
        font-weight: 600;
        font-size: 13px;
    }
    .status-progress {
        color: #1565c0;
        font-weight: 600;
        font-size: 13px;
    }
    .status-pending {
        color: #94a3b8;
        font-weight: 500;
        font-size: 13px;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if "qa_results" not in st.session_state:
    st.session_state.qa_results = None
if "last_run_meta" not in st.session_state:
    st.session_state.last_run_meta = None
if "active_nav" not in st.session_state:
    st.session_state.active_nav = "Run Validation"
if "check_options" not in st.session_state:
    st.session_state.check_options = {
        "pagination": True,
        "toc": True,
        "alt_text": True,
        "functionality": True,
        "nvda": True
    }

# Top Blue Navigation Header
st.markdown("""
<div class="top-navbar">
    <div class="top-navbar-title">
        <span>📖 Hurix QA Tool</span>
        <span class="top-navbar-divider">|</span>
        <span>EPUB Validation</span>
    </div>
    <div style="font-size: 14px; opacity: 0.9;">
        ⚙️ &nbsp;&nbsp; ❓
    </div>
</div>
""", unsafe_allow_html=True)

# Left Sidebar Navigation
with st.sidebar:
    st.markdown("### Navigation")
    nav_choice = st.radio(
        "Menu",
        ["▶️ Run Validation", "📄 View Results", "📊 Reports", "⚙️ Settings"],
        label_visibility="collapsed"
    )
    st.session_state.active_nav = nav_choice

# Helper: Format File Size
def format_size(bytes_val):
    mb = bytes_val / (1024 * 1024)
    return f"({mb:.1f} MB)"

# Helper: Render Checklist HTML
def render_checklist(steps_state):
    rows_html = '<div class="step-container">'
    for step_name, status in steps_state:
        if status == "Completed":
            icon = '<span class="green-tick">✓</span>'
            badge = '<span class="status-completed">Completed</span>'
            row_cls = "step-row"
        elif status == "In Progress...":
            icon = '<span style="color:#1565c0; font-size:18px;">⭕</span>'
            badge = '<span class="status-progress">In Progress...</span>'
            row_cls = "step-row step-row-active"
        elif status == "Failed":
            icon = '<span style="color:#d32f2f; font-size:18px;">❌</span>'
            badge = '<span style="color:#d32f2f; font-weight:600; font-size:13px;">Issues Found</span>'
            row_cls = "step-row"
        else:
            icon = '<span style="color:#94a3b8; font-size:16px;">🕒</span>'
            badge = '<span class="status-pending">Pending</span>'
            row_cls = "step-row"

        rows_html += f"""
        <div class="{row_cls}">
            <div class="step-left">{icon} <span>{step_name}</span></div>
            <div>{badge}</div>
        </div>
        """
    rows_html += '</div>'
    return rows_html

# Helper: Generate CSV Report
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
            "Description": "No errors or warnings found."
        })
    return output.getvalue().encode("utf-8")

# =====================================================================
# VIEW 1: RUN VALIDATION
# =====================================================================
if "Run Validation" in st.session_state.active_nav:
    st.markdown("""
    <div class="validation-header">
        <div class="check-badge">✓</div>
        <div>
            <div class="validation-title">EPUB QA Validation</div>
            <div class="validation-subtitle">Validating your EPUB file for quality, accessibility and compliance...</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # File Uploaders
    up_col1, up_col2 = st.columns(2)
    with up_col1:
        pdf_file = st.file_uploader("Input PDF (Optional)", type=["pdf"], key="pdf_up")
        if pdf_file:
            st.markdown(f"""
            <div class="file-card">
                <div class="file-info-left">
                    <div class="file-badge-pdf">PDF</div>
                    <div>
                        <div class="file-label">Input PDF</div>
                        <div class="file-name">{pdf_file.name}</div>
                        <div class="file-size">{format_size(pdf_file.size)}</div>
                    </div>
                </div>
                <div><span class="green-tick">✓</span></div>
            </div>
            """, unsafe_allow_html=True)

    with up_col2:
        output_file = st.file_uploader("Output ZIP / EPUB", type=["epub", "zip"], key="out_up")
        if output_file:
            st.markdown(f"""
            <div class="file-card">
                <div class="file-info-left">
                    <div class="file-badge-zip">ZIP</div>
                    <div>
                        <div class="file-label">Output ZIP / EPUB</div>
                        <div class="file-name">{output_file.name}</div>
                        <div class="file-size">{format_size(output_file.size)}</div>
                    </div>
                </div>
                <div><span class="green-tick">✓</span></div>
            </div>
            """, unsafe_allow_html=True)

    st.write("")
    btn_col1, btn_col2, _ = st.columns([1.5, 1.2, 5])
    start_btn = btn_col1.button("▶️ Start Validation", type="primary", use_container_width=True)
    cancel_btn = btn_col2.button("✖️ Cancel", use_container_width=True)

    if cancel_btn:
        st.warning("Validation cancelled by user.")
        st.stop()

    if start_btn:
        if not output_file:
            st.error("Please upload an Output ZIP / EPUB file to start validation.")
        else:
            start_dt = datetime.now().strftime("%d %b %Y, %I:%M %p")
            start_ts = time.time()

            # Metadata Strip Placeholder
            meta_placeholder = st.empty()
            progress_bar = st.progress(0.0)
            pct_text = st.empty()
            running_banner = st.empty()
            checklist_placeholder = st.empty()

            steps = [
                ["Checking EPUB structure & Pagination...", "Pending"],
                ["Validating TOC & Navigation Links...", "Pending"],
                ["Validating Accessibility (Alt Text)...", "Pending"],
                ["Checking Interactive Functionality (Page, Question & Option Clicks)...", "Pending"],
                ["Running NVDA Screen Reader Compliance Check...", "Pending"],
                ["Generating Error Report...", "Pending"]
            ]

            def update_ui(step_idx, step_status, pct, total_checks=18):
                elapsed = time.time() - start_ts
                est_str = f"{elapsed:.1f}s elapsed"
                for idx in range(len(steps)):
                    if idx < step_idx:
                        steps[idx][1] = "Completed"
                    elif idx == step_idx:
                        steps[idx][1] = step_status
                    else:
                        steps[idx][1] = "Pending"

                meta_placeholder.markdown(f"""
                <div class="meta-strip">
                    <div class="meta-item">
                        <div class="meta-icon">📄</div>
                        <div>
                            <div class="meta-label">File Name</div>
                            <div class="meta-value">{output_file.name}</div>
                        </div>
                    </div>
                    <div class="meta-item">
                        <div class="meta-icon">📚</div>
                        <div>
                            <div class="meta-label">Total Checks</div>
                            <div class="meta-value">{total_checks}</div>
                        </div>
                    </div>
                    <div class="meta-item">
                        <div class="meta-icon">🕒</div>
                        <div>
                            <div class="meta-label">Started At</div>
                            <div class="meta-value">{start_dt}</div>
                        </div>
                    </div>
                    <div class="meta-item">
                        <div class="meta-icon">⏳</div>
                        <div>
                            <div class="meta-label">Processing Time</div>
                            <div class="meta-value">{est_str}</div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                progress_bar.progress(min(pct, 1.0))
                pct_text.markdown(f"<div style='text-align:right; font-weight:700; color:#1565c0;'>{int(pct*100)}%</div>", unsafe_allow_html=True)
                running_banner.markdown("""
                <div style="margin: 6px 0;">
                    <span style="color:#1565c0; font-weight:700; font-size:15px;">⚙️ Running Validation...</span><br>
                    <span style="color:#64748b; font-size:12.5px;">Please keep this window open. This may take a few moments.</span>
                </div>
                """, unsafe_allow_html=True)
                checklist_placeholder.markdown(render_checklist(steps), unsafe_allow_html=True)

            # Execute QA Checks
            logs = {"static": [], "func": [], "pass": 0, "error": 0, "warning": 0, "issues": []}

            def add_issue(category, severity, file_name, element_id, description):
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

                # Step 0: EPUB Structure & Pagination
                update_ui(0, "In Progress...", 0.12)
                xhtml_files, toc_files = [], []
                for root, dirs, files in os.walk(extract_dir):
                    for file in files:
                        full_path = os.path.join(root, file)
                        if file.endswith('.xhtml') and 'toc' not in file.lower() and 'nav' not in file.lower():
                            xhtml_files.append(full_path)
                        if 'toc' in file.lower() or file.endswith('.ncx') or 'nav' in file.lower():
                            toc_files.append(full_path)

                xhtml_files.sort()
                total_checks_count = len(xhtml_files) + 5
                logs["static"].append(f"ℹ️ **Total Output XHTML Pages:** {len(xhtml_files)}")

                if pdf_path and st.session_state.check_options["pagination"]:
                    pdf_doc = fitz.open(pdf_path)
                    pdf_pages = len(pdf_doc)
                    logs["static"].append(f"ℹ️ **Input PDF Pages:** {pdf_pages}")
                    if pdf_pages != len(xhtml_files):
                        msg = f"Page count mismatch: Input PDF has {pdf_pages} pages, Output has {len(xhtml_files)} XHTML files."
                        logs["static"].append(f"❌ **[PAGINATION ERROR]** {msg}")
                        add_issue("Pagination", "ERROR", "Package Root", "Page Count", msg)
                        logs["error"] += 1
                    else:
                        logs["static"].append("✅ **[PASS]** Pagination count matches Input PDF.")
                        logs["pass"] += 1

                # Step 1: TOC & Navigation
                update_ui(1, "In Progress...", 0.28, total_checks_count)
                if st.session_state.check_options["toc"]:
                    if not toc_files:
                        msg = "No TOC file (toc.ncx / nav.xhtml) found in package."
                        logs["static"].append(f"❌ **[TOC ERROR]** {msg}")
                        add_issue("TOC", "ERROR", "Package Root", "TOC File", msg)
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
                                            add_issue("TOC", "ERROR", toc_name, href, msg)
                                            logs["error"] += 1
                                        elif target_id:
                                            with open(target_path, 'r', encoding='utf-8') as tf:
                                                if f'id="{target_id}"' not in tf.read():
                                                    msg = f"Broken anchor ID '#{target_id}' in '{target_file}'."
                                                    logs["static"].append(f"❌ **[TOC ERROR]** `{toc_name}`: {msg}")
                                                    add_issue("TOC", "ERROR", toc_name, href, msg)
                                                    logs["error"] += 1
                        logs["static"].append("✅ **[PASS]** TOC navigation links validated.")
                        logs["pass"] += 1

                # Step 2: Accessibility (Alt Text & Footer Page Marker)
                update_ui(2, "In Progress...", 0.45, total_checks_count)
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
                                add_issue("Pagination", "WARNING", filename, "footer > qNum", msg)
                                logs["warning"] += 1

                        if st.session_state.check_options["alt_text"]:
                            for img in soup.find_all('img'):
                                alt = img.get('alt')
                                src = img.get('src', 'unknown')
                                role = img.get('role', '')
                                if alt is None:
                                    msg = f"Missing 'alt' attribute for image '{src}'."
                                    logs["static"].append(f"❌ **[ALT ERROR]** `{filename}`: {msg}")
                                    add_issue("Alt Text", "ERROR", filename, src, msg)
                                    logs["error"] += 1
                                elif alt.strip() == "" and role not in ['presentation', 'none']:
                                    msg = f"Empty 'alt' attribute for image '{src}'."
                                    logs["static"].append(f"⚠️ **[ALT WARNING]** `{filename}`: {msg}")
                                    add_issue("Alt Text", "WARNING", filename, src, msg)
                                    logs["warning"] += 1

                # Step 3 & 4: Functionality & NVDA Screen Reader Checks
                update_ui(3, "In Progress...", 0.65, total_checks_count)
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
                            pct = 0.65 + (0.25 * ((idx + 1) / max(len(xhtml_files), 1)))
                            step_active = 4 if pct > 0.78 else 3
                            update_ui(step_active, "In Progress...", pct, total_checks_count)

                            file_url = f"file:///{os.path.abspath(html_path).replace(os.sep, '/')}"
                            page.goto(file_url)
                            page.wait_for_load_state("networkidle")

                            qnum_count = page.locator("[qNum]").count()
                            ans_count = page.locator("[ansBlock]").count()
                            if qnum_count == 0 and ans_count == 0:
                                continue

                            logs["func"].append(f"#### 📄 File: `{filename}` (Triggers: {qnum_count}, Answer Blocks: {ans_count})")

                            for i in range(qnum_count):
                                page.reload()
                                page.wait_for_load_state("networkidle")
                                el = page.locator("[qNum]").nth(i)
                                q_val = el.get_attribute("qNum")
                                label = el.inner_text().strip().replace('\n', ' ') or q_val

                                if re.match(r"^pg_\d+$", q_val):
                                    t_type, expected_prefix = "PAGE NUMBER", f"{q_val}_"
                                elif "#" in q_val:
                                    t_type, expected_prefix = "OPTION NUMBER", q_val
                                else:
                                    t_type, expected_prefix = "QUESTION NUMBER", q_val

                                if st.session_state.check_options["nvda"] and el.get_attribute("tabindex") == "-1":
                                    msg = f"[{t_type}] '{label}' ({q_val}) has tabindex='-1' (Unreachable via NVDA Tab key)."
                                    logs["func"].append(f"❌ **[NVDA ERROR]** {msg}")
                                    add_issue("NVDA Accessibility", "ERROR", filename, q_val, msg)
                                    logs["error"] += 1

                                if st.session_state.check_options["functionality"]:
                                    el.click(force=True)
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
                                        logs["func"].append(f"✅ **[PASS]** [{t_type}] `{label}` (`{q_val}`) -> Revealed {revealed}/{match_count} answers.")
                                        logs["pass"] += 1
                                    else:
                                        msg = f"[{t_type}] '{label}' ({q_val}) -> aria-expanded='{new_exp}', Revealed {revealed}/{match_count} answers."
                                        logs["func"].append(f"❌ **[FUNC ERROR]** {msg}")
                                        add_issue("Functionality", "ERROR", filename, q_val, msg)
                                        logs["error"] += 1

                            page.reload()
                            page.wait_for_load_state("networkidle")
                            ans_blocks = page.locator("[ansBlock]")
                            for i in range(ans_blocks.count()):
                                ans_el = ans_blocks.nth(i)
                                ans_id = ans_el.get_attribute("ansBlock")
                                if st.session_state.check_options["nvda"] and ans_el.get_attribute("tabindex") == "-1":
                                    msg = f"[ANSWER BOX] '{ans_id}' has tabindex='-1' (Unreachable via NVDA Tab key)."
                                    logs["func"].append(f"❌ **[NVDA ERROR]** {msg}")
                                    add_issue("NVDA Accessibility", "ERROR", filename, ans_id, msg)
                                    logs["error"] += 1

                                if st.session_state.check_options["functionality"]:
                                    ans_el.click(force=True)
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
                                        add_issue("Functionality", "ERROR", filename, ans_id, msg)
                                        logs["error"] += 1

                        browser.close()

                # Step 5: Generating Report
                update_ui(5, "In Progress...", 0.96, total_checks_count)
                time.sleep(0.3)
                total_duration = time.time() - start_ts

                steps[-1][1] = "Completed"
                progress_bar.progress(1.0)
                pct_text.markdown("<div style='text-align:right; font-weight:700; color:#2e7d32;'>100%</div>", unsafe_allow_html=True)
                running_banner.markdown(f"""
                <div style="margin: 6px 0;">
                    <span style="color:#2e7d32; font-weight:700; font-size:15px;">✅ Validation Completed in {total_duration:.2f}s</span><br>
                    <span style="color:#64748b; font-size:12.5px;">Switch to <b>View Results</b> or <b>Reports</b> on the left menu, or download the CSV report below.</span>
                </div>
                """, unsafe_allow_html=True)
                checklist_placeholder.markdown(render_checklist(steps), unsafe_allow_html=True)

                st.session_state.qa_results = logs
                st.session_state.last_run_meta = {
                    "file_name": output_file.name,
                    "started_at": start_dt,
                    "duration": f"{total_duration:.2f}s",
                    "total_checks": total_checks_count
                }

    # Show Quick Summary & Download if results exist
    if st.session_state.qa_results:
        res = st.session_state.qa_results
        st.divider()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("✅ Passed Checks", res["pass"])
        m2.metric("❌ Total Errors", res["error"])
        m3.metric("⚠️ Warnings", res["warning"])
        m4.metric("⏱️ Processing Time", st.session_state.last_run_meta["duration"])

        csv_bytes = generate_csv_report(res["issues"])
        st.download_button(
            label="📥 Download Error Report (CSV)",
            data=csv_bytes,
            file_name=f"QA_Report_{os.path.splitext(st.session_state.last_run_meta['file_name'])[0]}.csv",
            mime="text/csv",
            type="primary"
        )

# =====================================================================
# VIEW 2: VIEW RESULTS
# =====================================================================
elif "View Results" in st.session_state.active_nav:
    st.subheader("📄 Detailed Validation Results")
    if not st.session_state.qa_results:
        st.info("No validation results available yet. Please go to **Run Validation** and upload a file.")
    else:
        res = st.session_state.qa_results
        t1, t2, t3 = st.tabs([
            "🚨 Error & Warning Table",
            "📑 Pagination, TOC & Alt Text Logs",
            "🖱️ Functionality & NVDA Logs"
        ])
        with t1:
            if res["issues"]:
                st.dataframe(res["issues"], use_container_width=True)
            else:
                st.success("No errors or warnings found.")
        with t2:
            for line in res["static"]:
                st.markdown(line)
        with t3:
            for line in res["func"]:
                st.markdown(line)

# =====================================================================
# VIEW 3: REPORTS
# =====================================================================
elif "Reports" in st.session_state.active_nav:
    st.subheader("📊 QA Validation Reports")
    if not st.session_state.qa_results:
        st.info("Run a validation first to generate downloadable reports.")
    else:
        res = st.session_state.qa_results
        meta = st.session_state.last_run_meta
        st.write(f"**Package:** `{meta['file_name']}` | **Validated On:** `{meta['started_at']}` | **Duration:** `{meta['duration']}`")
        st.dataframe(res["issues"], use_container_width=True)
        csv_bytes = generate_csv_report(res["issues"])
        st.download_button(
            label="📥 Export Full Error Report (CSV)",
            data=csv_bytes,
            file_name=f"QA_Report_{os.path.splitext(meta['file_name'])[0]}.csv",
            mime="text/csv",
            type="primary"
        )

# =====================================================================
# VIEW 4: SETTINGS
# =====================================================================
elif "Settings" in st.session_state.active_nav:
    st.subheader("⚙️ Validation Rule Settings")
    st.write("Enable or disable specific QA validation modules:")
    st.session_state.check_options["pagination"] = st.checkbox("Validate Pagination & Footer Page Markers", value=st.session_state.check_options["pagination"])
    st.session_state.check_options["toc"] = st.checkbox("Validate TOC & Navigation Links", value=st.session_state.check_options["toc"])
    st.session_state.check_options["alt_text"] = st.checkbox("Validate Image Alt Text Attributes", value=st.session_state.check_options["alt_text"])
    st.session_state.check_options["functionality"] = st.checkbox("Validate Click-to-Reveal Functionality (Page, Question, Option)", value=st.session_state.check_options["functionality"])
    st.session_state.check_options["nvda"] = st.checkbox("Validate NVDA Screen Reader Keyboard Accessibility (tabindex & ARIA)", value=st.session_state.check_options["nvda"])
    st.success("Settings saved automatically for this session.")
