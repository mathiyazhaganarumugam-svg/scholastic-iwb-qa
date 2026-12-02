import streamlit as st
import os
import re
import time
import csv
import io
import warnings
import zipfile
from datetime import datetime
import fitz  # PyMuPDF
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from playwright.sync_api import sync_playwright

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

st.set_page_config(
    page_title="Scholastic IWB QA Studio",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

    .stApp {
        background-color: #f8fafc !important;
        color: #0f172a !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }
    #MainMenu, footer, header {visibility: hidden;}
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 3rem !important;
        max-width: 1150px !important;
    }
    .saas-header {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 18px 26px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 22px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .header-left { display: flex; align-items: center; gap: 14px; }
    .app-icon {
        background: linear-gradient(135deg, #2563eb 0%, #4f46e5 100%);
        color: #ffffff; width: 44px; height: 44px; border-radius: 12px;
        display: flex; align-items: center; justify-content: center;
        font-size: 20px; font-weight: 700;
    }
    .app-title { font-size: 20px; font-weight: 800; color: #0f172a; margin: 0; }
    .app-subtitle { font-size: 13px; color: #64748b; margin: 2px 0 0 0; }
    .status-badge {
        background: #ecfdf5; border: 1px solid #a7f3d0; color: #059669;
        padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
        display: flex; align-items: center; gap: 7px;
    }
    .status-dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; }
    .stTabs [data-baseweb="tab-list"] {
        background-color: #eef2f6; padding: 5px; border-radius: 12px; gap: 6px; border: 1px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 9px !important; padding: 8px 18px !important; font-weight: 600 !important;
        font-size: 13.5px !important; color: #475569 !important; background-color: transparent !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important; color: #2563eb !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08) !important;
    }
    .stTabs [data-baseweb="tab-highlight"] { display: none !important; }
    .upload-header { font-size: 14px; font-weight: 700; color: #1e293b; margin-bottom: 8px; }
    [data-testid="stFileUploader"] {
        background-color: #ffffff !important; border: 1.5px dashed #cbd5e1 !important;
        border-radius: 14px !important; padding: 12px !important;
    }
    .file-pill-card {
        background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px;
        padding: 12px 16px; margin-top: 10px; display: flex; align-items: center; justify-content: space-between;
    }
    .file-left { display: flex; align-items: center; gap: 12px; }
    .badge-pdf {
        background: #fef2f2; color: #dc2626; border: 1px solid #fecaca;
        font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700; padding: 5px 9px; border-radius: 8px;
    }
    .badge-zip {
        background: #eff6ff; color: #2563eb; border: 1px solid #bfdbfe;
        font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700; padding: 5px 9px; border-radius: 8px;
    }
    .file-title { font-size: 13.5px; font-weight: 600; color: #0f172a; }
    .file-sub { font-size: 11.5px; color: #64748b; font-family: 'JetBrains Mono', monospace; }
    .verified-tag { background: #ecfdf5; color: #059669; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; }
    .kpi-wrapper { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 20px 0; }
    .kpi-card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 16px 20px; }
    .kpi-title { font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-number { font-size: 26px; font-weight: 800; margin-top: 4px; font-family: 'JetBrains Mono', monospace; }
    .checklist-card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; margin-top: 12px; }
    .chk-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 18px; border-bottom: 1px solid #f1f5f9; font-size: 13.5px; color: #1e293b; }
    .chk-row:last-child { border-bottom: none; }
    .chk-active { background-color: #eff6ff; font-weight: 600; color: #1d4ed8; }
    .pill-done { background: #ecfdf5; color: #059669; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
    .pill-run { background: #dbeafe; color: #2563eb; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
    .pill-wait { background: #f1f5f9; color: #64748b; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 600; }
    div.stButton > button[kind="primary"] {
        background-color: #2563eb !important; color: #ffffff !important; border: none !important;
        border-radius: 10px !important; font-weight: 600 !important; padding: 0.6rem 1.4rem !important;
    }
</style>
""", unsafe_allow_html=True)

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

st.markdown("""
<div class="saas-header">
    <div class="header-left">
        <div class="app-icon">📘</div>
        <div>
            <div class="app-title">Scholastic IWB QA Validator</div>
            <div class="app-subtitle">Automated EPUB3 Pagination, TOC, Functionality & NVDA Accessibility Audit</div>
        </div>
    </div>
    <div class="status-badge">
        <span class="status-dot"></span>
        <span>System Ready</span>
    </div>
</div>
""", unsafe_allow_html=True)

def format_size(bytes_val):
    return f"{bytes_val / (1024 * 1024):.2f} MB"

def render_checklist(steps_state):
    html = '<div class="checklist-card">'
    for title, status in steps_state:
        if status == "DONE":
            icon, badge, cls = "✅", '<span class="pill-done">Completed</span>', "chk-row"
        elif status == "RUNNING":
            icon, badge, cls = "🔄", '<span class="pill-run">In Progress...</span>', "chk-row chk-active"
        else:
            icon, badge, cls = "⏳", '<span class="pill-wait">Pending</span>', "chk-row"
        html += f'<div class="{cls}"><div style="display:flex;align-items:center;gap:10px;"><span>{icon}</span><span>{title}</span></div><div>{badge}</div></div>'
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
            "Description": "No errors or warnings found."
        })
    return output.getvalue().encode("utf-8")

def safe_trigger_click(locator_el):
    try:
        locator_el.dispatch_event("click", timeout=1500)
        return True, None
    except Exception:
        try:
            locator_el.click(force=True, timeout=1500)
            return True, None
        except Exception as e2:
            return False, str(e2).splitlines()[0]

def reset_page_answers(page):
    page.evaluate("""() => {
        document.querySelectorAll('[qNum]').forEach(el => {
            if (el.hasAttribute('aria-expanded')) el.setAttribute('aria-expanded', 'false');
        });
        document.querySelectorAll('[ansBlock]').forEach(el => {
            el.classList.add('student-hide');
            if (el.hasAttribute('aria-pressed')) el.setAttribute('aria-pressed', 'false');
        });
    }""")

tab_run, tab_report, tab_settings = st.tabs([
    "▶️ Run QA Validation",
    "📋 Error Report",
    "⚙️ Validation Rules"
])

# =====================================================================
# TAB 1: RUN QA VALIDATION
# =====================================================================
with tab_run:
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown('<div class="upload-header">📄 1. Input Source PDF (Optional)</div>', unsafe_allow_html=True)
        pdf_file = st.file_uploader("Upload Input PDF", type=["pdf"], label_visibility="collapsed")
        if pdf_file:
            st.markdown(f"""
            <div class="file-pill-card">
                <div class="file-left">
                    <span class="badge-pdf">PDF</span>
                    <div>
                        <div class="file-title">{pdf_file.name}</div>
                        <div class="file-sub">{format_size(pdf_file.size)}</div>
                    </div>
                </div>
                <span class="verified-tag">✓ Loaded</span>
            </div>
            """, unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="upload-header">📦 2. Output Deliverable (.EPUB / .ZIP)</div>', unsafe_allow_html=True)
        output_file = st.file_uploader("Upload Output Package", type=["epub", "zip"], label_visibility="collapsed")
        if output_file:
            st.markdown(f"""
            <div class="file-pill-card">
                <div class="file-left">
                    <span class="badge-zip">EPUB / ZIP</span>
                    <div>
                        <div class="file-title">{output_file.name}</div>
                        <div class="file-sub">{format_size(output_file.size)}</div>
                    </div>
                </div>
                <span class="verified-tag">✓ Ready</span>
            </div>
            """, unsafe_allow_html=True)

    st.write("")
    btn_col, _ = st.columns([2, 6])
    run_btn = btn_col.button("🚀 Start QA Validation", type="primary", use_container_width=True)

    if run_btn:
        if not output_file:
            st.error("Please upload an Output (.epub or .zip) file before starting validation.")
        else:
            start_ts = time.time()
            started_str = datetime.now().strftime("%d %b %Y, %I:%M %p")

            status_banner = st.empty()
            progress_bar = st.progress(0.0)
            checklist_area = st.empty()

            steps = [
                ["Reading Package in Memory & Checking Pagination", "PENDING"],
                ["Validating Table of Contents (TOC) & Anchor Links", "PENDING"],
                ["Checking Image Alt Text & Footer Page Markers", "PENDING"],
                ["Testing Click-to-Reveal Functionality (Page, Question, Option)", "PENDING"],
                ["Auditing NVDA Screen Reader Focus & ARIA Attributes", "PENDING"],
                ["Generating CSV Error Report", "PENDING"]
            ]

            def update_progress(active_idx, pct, msg):
                elapsed = time.time() - start_ts
                for i in range(len(steps)):
                    steps[i][1] = "DONE" if i < active_idx else ("RUNNING" if i == active_idx else "PENDING")

                status_banner.markdown(f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0; padding:10px 14px; background:#eff6ff; border:1px solid #bfdbfe; border-radius:10px;">
                    <span style="color:#1d4ed8; font-weight:600; font-size:13.5px;">🔄 {msg}</span>
                    <span style="font-family:'JetBrains Mono', monospace; color:#1e40af; font-weight:700; font-size:13px;">
                        {int(pct*100)}% &nbsp;|&nbsp; ⏱️ {elapsed:.2f}s
                    </span>
                </div>
                """, unsafe_allow_html=True)
                progress_bar.progress(min(pct, 1.0))
                checklist_area.markdown(render_checklist(steps), unsafe_allow_html=True)

            results = {"pass": 0, "error": 0, "warning": 0, "issues": []}

            def log_issue(category, severity, file_name, element_id, description):
                results["issues"].append({
                    "Category": category,
                    "Severity": severity,
                    "File": file_name,
                    "Element / Reference": element_id,
                    "Description": description
                })

            try:
                # Read ZIP/EPUB purely in RAM (Avoids Linux inotify watch limit crash)
                zip_bytes = io.BytesIO(output_file.getvalue())
                with zipfile.ZipFile(zip_bytes, 'r') as zf:
                    all_names = zf.namelist()
                    xhtml_names = sorted([
                        n for n in all_names
                        if n.lower().endswith('.xhtml') and 'toc' not in n.lower() and 'nav' not in n.lower()
                    ])
                    toc_names = sorted([
                        n for n in all_names
                        if 'toc' in n.lower() or n.lower().endswith('.ncx') or 'nav' in n.lower()
                    ])

                    # Step 0: Pagination
                    update_progress(0, 0.12, "Checking pagination parity...")
                    if pdf_file and st.session_state.check_options["pagination"]:
                        with fitz.open(stream=pdf_file.getvalue(), filetype="pdf") as pdf_doc:
                            pdf_pages = len(pdf_doc)
                        if pdf_pages != len(xhtml_names):
                            msg = f"Page count mismatch: Input PDF has {pdf_pages} pages, Output has {len(xhtml_names)} XHTML files."
                            log_issue("Pagination", "ERROR", "Package Root", "Page Count", msg)
                            results["error"] += 1
                        else:
                            results["pass"] += 1

                    # Step 1: TOC
                    update_progress(1, 0.25, "Validating TOC links and anchors...")
                    if st.session_state.check_options["toc"]:
                        if not toc_names:
                            log_issue("TOC", "ERROR", "Package Root", "TOC File", "No TOC file (toc.ncx / nav.xhtml) found in package.")
                            results["error"] += 1
                        else:
                            all_names_set = set(all_names)
                            for toc_name in toc_names:
                                toc_content = zf.read(toc_name).decode('utf-8', errors='ignore')
                                toc_soup = BeautifulSoup(toc_content, 'lxml')
                                links = toc_soup.find_all('a') or toc_soup.find_all('content')
                                toc_dir = os.path.dirname(toc_name)
                                for link in links:
                                    href = link.get('href') or link.get('src')
                                    if href:
                                        target_file = href.split('#')[0]
                                        target_id = href.split('#')[1] if '#' in href else None
                                        resolved = os.path.normpath(os.path.join(toc_dir, target_file)).replace('\\', '/')
                                        if resolved.startswith('./'):
                                            resolved = resolved[2:]
                                        if resolved not in all_names_set:
                                            log_issue("TOC", "ERROR", os.path.basename(toc_name), href, f"Broken file link '{href}'.")
                                            results["error"] += 1
                                        elif target_id:
                                            target_html = zf.read(resolved).decode('utf-8', errors='ignore')
                                            if f'id="{target_id}"' not in target_html:
                                                log_issue("TOC", "ERROR", os.path.basename(toc_name), href, f"Broken anchor ID '#{target_id}' in '{target_file}'.")
                                                results["error"] += 1
                            results["pass"] += 1

                    # Step 2: Alt Text & Footer Markers
                    update_progress(2, 0.40, "Checking image alt text and footer page markers...")
                    for xname in xhtml_names:
                        fname = os.path.basename(xname)
                        html_str = zf.read(xname).decode('utf-8', errors='ignore')
                        soup = BeautifulSoup(html_str, 'lxml')

                        if st.session_state.check_options["pagination"]:
                            footer_pg = soup.find('footer')
                            pg_trigger = footer_pg.find(attrs={"qNum": re.compile(r"^pg_\d+$")}) if footer_pg else None
                            if not pg_trigger:
                                log_issue("Pagination", "WARNING", fname, "footer > qNum", "Footer Page Number trigger (qNum='pg_X') is missing.")
                                results["warning"] += 1

                        if st.session_state.check_options["alt_text"]:
                            for img in soup.find_all('img'):
                                alt = img.get('alt')
                                src = img.get('src', 'unknown')
                                role = img.get('role', '')
                                if alt is None:
                                    log_issue("Alt Text", "ERROR", fname, src, f"Missing 'alt' attribute for image '{src}'.")
                                    results["error"] += 1
                                elif alt.strip() == "" and role not in ['presentation', 'none']:
                                    log_issue("Alt Text", "WARNING", fname, src, f"Empty 'alt' attribute for image '{src}'.")
                                    results["warning"] += 1

                    # Step 3 & 4: Functionality & NVDA (Loaded via page.set_content in memory)
                    if st.session_state.check_options["functionality"] or st.session_state.check_options["nvda"]:
                        js_cache = {}
                        for name in all_names:
                            if name.lower().endswith('.js'):
                                js_cache[os.path.basename(name)] = zf.read(name).decode('utf-8', errors='ignore')

                        with sync_playwright() as p:
                            chromium_path = "/usr/bin/chromium" if os.path.exists("/usr/bin/chromium") else None
                            browser = p.chromium.launch(
                                executable_path=chromium_path,
                                headless=True,
                                args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
                            )
                            context = browser.new_context()
                            page = context.new_page()

                            for idx, xname in enumerate(xhtml_names):
                                fname = os.path.basename(xname)
                                pct = 0.45 + (0.45 * ((idx + 1) / max(len(xhtml_names), 1)))
                                active_step = 4 if pct > 0.70 else 3
                                update_progress(active_step, pct, f"Testing Functionality & NVDA on {fname} ({idx+1}/{len(xhtml_names)})...")

                                raw_html = zf.read(xname).decode('utf-8', errors='ignore')
                                # Inline local scripts so set_content executes Scholastic JS without disk extraction
                                for js_name, js_code in js_cache.items():
                                    if js_name in raw_html:
                                        raw_html = re.sub(
                                            rf'<script[^>]*src=["\'][^"\']*{re.escape(js_name)}["\'][^>]*></script>',
                                            f'<script>{js_code}</script>',
                                            raw_html
                                        )

                                page.set_content(raw_html, wait_until="domcontentloaded")
                                page.wait_for_timeout(50)

                                qnum_count = page.locator("[qNum]").count()
                                ans_count = page.locator("[ansBlock]").count()
                                if qnum_count == 0 and ans_count == 0:
                                    continue

                                for i in range(qnum_count):
                                    reset_page_answers(page)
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
                                        log_issue("NVDA Accessibility", "ERROR", fname, q_val, f"[{t_type}] '{label}' ({q_val}) has tabindex='-1' (Unreachable via NVDA Tab key).")
                                        results["error"] += 1

                                    if st.session_state.check_options["functionality"]:
                                        clicked, click_err = safe_trigger_click(el)
                                        if not clicked:
                                            log_issue("Functionality", "ERROR", fname, q_val, f"[{t_type}] '{label}' ({q_val}) click failed ({click_err}).")
                                            results["error"] += 1
                                            continue

                                        page.wait_for_timeout(40)
                                        new_exp = el.get_attribute("aria-expanded")
                                        matching_ans = page.locator(f"[ansBlock^='{expected_prefix}']")
                                        match_count = matching_ans.count()
                                        revealed = sum(
                                            1 for j in range(match_count)
                                            if "student-hide" not in (matching_ans.nth(j).get_attribute("class") or "")
                                            or matching_ans.nth(j).get_attribute("aria-pressed") == "true"
                                        )

                                        if match_count > 0 and revealed == match_count and new_exp == "true":
                                            results["pass"] += 1
                                        else:
                                            log_issue("Functionality", "ERROR", fname, q_val, f"[{t_type}] '{label}' ({q_val}) -> aria-expanded='{new_exp}', Revealed {revealed}/{match_count} answers.")
                                            results["error"] += 1

                                reset_page_answers(page)
                                ans_blocks = page.locator("[ansBlock]")
                                for i in range(ans_blocks.count()):
                                    ans_el = ans_blocks.nth(i)
                                    ans_id = ans_el.get_attribute("ansBlock") or f"ansBlock_{i}"
                                    if st.session_state.check_options["nvda"] and ans_el.get_attribute("tabindex") == "-1":
                                        log_issue("NVDA Accessibility", "ERROR", fname, ans_id, f"[ANSWER BOX] '{ans_id}' has tabindex='-1' (Unreachable via NVDA Tab key).")
                                        results["error"] += 1

                                    if st.session_state.check_options["functionality"]:
                                        clicked, click_err = safe_trigger_click(ans_el)
                                        if not clicked:
                                            log_issue("Functionality", "ERROR", fname, ans_id, f"[ANSWER BOX] '{ans_id}' click failed ({click_err}).")
                                            results["error"] += 1
                                            continue

                                        page.wait_for_timeout(30)
                                        pressed = ans_el.get_attribute("aria-pressed")
                                        cls = ans_el.get_attribute("class") or ""

                                        if pressed == "true" or "student-hide" not in cls:
                                            results["pass"] += 1
                                        else:
                                            log_issue("Functionality", "ERROR", fname, ans_id, f"[ANSWER BOX] '{ans_id}' clicked, but answer content remained hidden.")
                                            results["error"] += 1

                            context.close()
                            browser.close()

                # Step 5: Report Generation
                update_progress(5, 0.96, "Generating CSV error report...")
                time.sleep(0.1)
                total_duration = time.time() - start_ts

                for s in steps:
                    s[1] = "DONE"
                progress_bar.progress(1.0)
                status_banner.markdown(f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0; padding:10px 14px; background:#ecfdf5; border:1px solid #a7f3d0; border-radius:10px;">
                    <span style="color:#059669; font-weight:700; font-size:14px;">✅ QA Validation Completed Successfully</span>
                    <span style="font-family:'JetBrains Mono', monospace; color:#047857; font-weight:700; font-size:13px;">
                        100% &nbsp;|&nbsp; ⏱️ Total Time: {total_duration:.2f}s
                    </span>
                </div>
                """, unsafe_allow_html=True)
                checklist_area.markdown(render_checklist(steps), unsafe_allow_html=True)

                st.session_state.qa_results = results
                st.session_state.last_run_meta = {
                    "file_name": output_file.name,
                    "started_at": started_str,
                    "duration": f"{total_duration:.2f}s"
                }

            except Exception as fatal_err:
                st.error(f"Validation encountered an unexpected error: {fatal_err}")

    # KPI Summary Cards & Download Button
    if st.session_state.qa_results:
        res = st.session_state.qa_results
        meta = st.session_state.last_run_meta

        st.markdown(f"""
        <div class="kpi-wrapper">
            <div class="kpi-card">
                <div class="kpi-title">Passed Checks</div>
                <div class="kpi-number" style="color:#059669;">{res['pass']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Errors Found</div>
                <div class="kpi-number" style="color:#dc2626;">{res['error']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Warnings</div>
                <div class="kpi-number" style="color:#d97706;">{res['warning']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Processing Time</div>
                <div class="kpi-number" style="color:#2563eb;">{meta['duration']}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        csv_bytes = generate_csv_report(res["issues"])
        st.download_button(
            label="📥 Download Error Report (CSV)",
            data=csv_bytes,
            file_name=f"QA_Error_Report_{os.path.splitext(meta['file_name'])[0]}.csv",
            mime="text/csv",
            type="primary"
        )

# =====================================================================
# TAB 2: ERROR REPORT TABLE
# =====================================================================
with tab_report:
    if not st.session_state.qa_results:
        st.info("No error report available yet. Run a validation in the **Run QA Validation** tab first.")
    else:
        res = st.session_state.qa_results
        meta = st.session_state.last_run_meta
        st.markdown(f"**Package:** `{meta['file_name']}` &nbsp;|&nbsp; **Run Time:** `{meta['started_at']}` &nbsp;|&nbsp; **Duration:** `{meta['duration']}`")

        if res["issues"]:
            st.dataframe(res["issues"], use_container_width=True)
        else:
            st.success("Zero errors or warnings found.")

# =====================================================================
# TAB 3: VALIDATION RULES
# =====================================================================
with tab_settings:
    st.markdown("#### Active QA Validation Rules")
    st.session_state.check_options["pagination"] = st.checkbox("Validate Pagination & Footer Page Markers", value=st.session_state.check_options["pagination"])
    st.session_state.check_options["toc"] = st.checkbox("Validate TOC Navigation & Anchor Links", value=st.session_state.check_options["toc"])
    st.session_state.check_options["alt_text"] = st.checkbox("Validate Image Alt Text Attributes", value=st.session_state.check_options["alt_text"])
    st.session_state.check_options["functionality"] = st.checkbox("Validate Click-to-Reveal Functionality (Page, Question, Option)", value=st.session_state.check_options["functionality"])
    st.session_state.check_options["nvda"] = st.checkbox("Validate NVDA Screen Reader Keyboard & ARIA Compliance", value=st.session_state.check_options["nvda"])
