import streamlit as st
import os
import re
import time
import csv
import io
import zipfile
import tempfile
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

st.set_page_config(page_title="Scholastic IWB QA Validator", layout="wide")
st.title("📘 Scholastic IWB Automated QA Validator")
st.write("Upload the Input PDF and Output (.epub / .zip) package to validate Pagination, TOC, Interactive Functionality, NVDA Screen Reader Accessibility, and Alt Text.")

col1, col2 = st.columns(2)
with col1:
    pdf_file = st.file_uploader("1. Upload Input PDF (Optional)", type=["pdf"])
with col2:
    output_file = st.file_uploader("2. Upload Output File (.epub or .zip)", type=["epub", "zip"])


def run_qa(extract_dir, pdf_path, progress_bar, status_text, timer_text, start_time):
    logs = {"static": [], "func": [], "pass": 0, "error": 0, "warning": 0, "issues": []}
    xhtml_files, toc_files = [], []

    def update_status(msg, pct):
        elapsed = time.time() - start_time
        progress_bar.progress(min(pct, 1.0))
        status_text.markdown(f"**Current Task:** {msg}")
        timer_text.markdown(f"⏱️ **Elapsed Time:** `{elapsed:.2f}s`")

    def add_issue(category, severity, file_name, element_id, description):
        logs["issues"].append({
            "Category": category,
            "Severity": severity,
            "File": file_name,
            "Element / Reference": element_id,
            "Description": description
        })

    update_status("Scanning package directory structure...", 0.05)

    for root, dirs, files in os.walk(extract_dir):
        for file in files:
            full_path = os.path.join(root, file)
            if file.endswith('.xhtml') and 'toc' not in file.lower() and 'nav' not in file.lower():
                xhtml_files.append(full_path)
            if 'toc' in file.lower() or file.endswith('.ncx') or 'nav' in file.lower():
                toc_files.append(full_path)

    xhtml_files.sort()
    logs["static"].append(f"ℹ️ **Total Output XHTML Pages:** {len(xhtml_files)}")

    # 1. Pagination Check
    update_status("Validating Pagination against Input PDF...", 0.10)
    if pdf_path:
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

    # 2. Alt Text & Footer Page Number Check
    update_status("Checking Alt Text and Footer Page Markers...", 0.15)
    for html_path in xhtml_files:
        filename = os.path.basename(html_path)
        with open(html_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'lxml')
            footer_pg = soup.find('footer')
            pg_trigger = footer_pg.find(attrs={"qNum": re.compile(r"^pg_\d+$")}) if footer_pg else None
            if not pg_trigger:
                msg = "Footer Page Number trigger (qNum='pg_X') is missing."
                logs["static"].append(f"⚠️ **[PAGINATION WARNING]** `{filename}`: {msg}")
                add_issue("Pagination", "WARNING", filename, "footer > qNum", msg)
                logs["warning"] += 1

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
                    msg = f"Empty 'alt' attribute for image '{src}' without presentation role."
                    logs["static"].append(f"⚠️ **[ALT WARNING]** `{filename}`: {msg}")
                    add_issue("Alt Text", "WARNING", filename, src, msg)
                    logs["warning"] += 1

    # 3. TOC Check
    update_status("Validating Table of Contents (TOC) links and anchors...", 0.22)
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
                if not links:
                    msg = "No navigation links found inside TOC file."
                    logs["static"].append(f"❌ **[TOC ERROR]** `{toc_name}`: {msg}")
                    add_issue("TOC", "ERROR", toc_name, "Links", msg)
                    logs["error"] += 1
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
                                    msg = f"Broken anchor ID '#{target_id}' in target file '{target_file}'."
                                    logs["static"].append(f"❌ **[TOC ERROR]** `{toc_name}`: {msg}")
                                    add_issue("TOC", "ERROR", toc_name, href, msg)
                                    logs["error"] += 1
        logs["static"].append("✅ **[PASS]** TOC navigation links validated.")
        logs["pass"] += 1

    # 4. Functionality & NVDA Screen Reader Check
    total_pages = max(len(xhtml_files), 1)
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
            pct = 0.25 + (0.75 * ((idx + 1) / total_pages))
            update_status(f"Testing Functionality & NVDA Accessibility on `{filename}` ({idx + 1}/{total_pages})...", pct)

            file_url = f"file:///{os.path.abspath(html_path).replace(os.sep, '/')}"
            page.goto(file_url)
            page.wait_for_load_state("networkidle")

            qnum_count = page.locator("[qNum]").count()
            ans_count = page.locator("[ansBlock]").count()
            if qnum_count == 0 and ans_count == 0:
                continue

            logs["func"].append(f"#### 📄 File: `{filename}` (Triggers: {qnum_count}, Answer Blocks: {ans_count})")

            # Test Page, Question, and Option Triggers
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

                if el.get_attribute("tabindex") == "-1":
                    msg = f"[{t_type}] '{label}' ({q_val}) has tabindex='-1' (Unreachable via NVDA keyboard Tab)."
                    logs["func"].append(f"❌ **[NVDA ERROR]** {msg}")
                    add_issue("NVDA Accessibility", "ERROR", filename, q_val, msg)
                    logs["error"] += 1

                el.click(force=True)
                page.wait_for_timeout(120)
                new_exp = el.get_attribute("aria-expanded")
                matching_ans = page.locator(f"[ansBlock^='{expected_prefix}']")
                match_count = matching_ans.count()
                revealed = sum(
                    1 for j in range(match_count)
                    if "student-hide" not in (matching_ans.nth(j).get_attribute("class") or "")
                    or matching_ans.nth(j).get_attribute("aria-pressed") == "true"
                )

                if match_count > 0 and revealed == match_count and new_exp == "true":
                    logs["func"].append(f"✅ **[PASS]** [{t_type}] `{label}` (`{q_val}`) -> `aria-expanded='true'`, Revealed {revealed}/{match_count} answers.")
                    logs["pass"] += 1
                else:
                    msg = f"[{t_type}] '{label}' ({q_val}) -> aria-expanded='{new_exp}', Revealed {revealed}/{match_count} answers."
                    logs["func"].append(f"❌ **[FUNC ERROR]** {msg}")
                    add_issue("Functionality", "ERROR", filename, q_val, msg)
                    logs["error"] += 1

            # Test Individual Answer Blocks
            page.reload()
            page.wait_for_load_state("networkidle")
            ans_blocks = page.locator("[ansBlock]")
            for i in range(ans_blocks.count()):
                ans_el = ans_blocks.nth(i)
                ans_id = ans_el.get_attribute("ansBlock")
                if ans_el.get_attribute("tabindex") == "-1":
                    msg = f"[ANSWER BOX] '{ans_id}' has tabindex='-1' (Unreachable via NVDA keyboard Tab)."
                    logs["func"].append(f"❌ **[NVDA ERROR]** {msg}")
                    add_issue("NVDA Accessibility", "ERROR", filename, ans_id, msg)
                    logs["error"] += 1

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

    update_status("QA Validation Completed!", 1.0)
    return logs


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


if st.button("🚀 Run QA Validation", type="primary"):
    if not output_file:
        st.error("Please upload an Output (.epub or .zip) file before running validation.")
    else:
        start_time = time.time()
        progress_bar = st.progress(0.0)
        p_col1, p_col2 = st.columns([3, 1])
        status_text = p_col1.empty()
        timer_text = p_col2.empty()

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

            results = run_qa(extract_dir, pdf_path, progress_bar, status_text, timer_text, start_time)
            total_duration = time.time() - start_time

        st.success(f"Validation completed in **{total_duration:.2f} seconds**.")

        # Summary Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("✅ Passed", results["pass"])
        m2.metric("❌ Errors", results["error"])
        m3.metric("⚠️ Warnings", results["warning"])
        m4.metric("⏱️ Total Time", f"{total_duration:.2f}s")

        # Download Error Report Section
        csv_data = generate_csv_report(results["issues"])
        report_filename = f"QA_Error_Report_{os.path.splitext(output_file.name)[0]}.csv"
        st.download_button(
            label="📥 Download Error Report (CSV)",
            data=csv_data,
            file_name=report_filename,
            mime="text/csv",
            type="primary"
        )

        # Detailed Tabs
        tab1, tab2, tab3 = st.tabs([
            "🚨 Error & Warning Summary",
            "1️⃣ Pagination, TOC & Alt Text",
            "2️⃣ Functionality & NVDA Screen Reader"
        ])

        with tab1:
            if results["issues"]:
                st.dataframe(results["issues"], use_container_width=True)
            else:
                st.info("Zero errors or warnings detected across all checks.")

        with tab2:
            for item in results["static"]:
                st.markdown(item)

        with tab3:
            for item in results["func"]:
                st.markdown(item)
