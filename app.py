import streamlit as st
import os
import re
import zipfile
import tempfile
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

st.set_page_config(page_title="Scholastic IWB QA Tool", layout="wide")
st.title("📘 Scholastic IWB Automated QA Validator")
st.write("Input PDF matrum Output (.epub / .zip) file-ah upload panni Pagination, TOC, Functionality, NVDA & Alt Text check pannunga.")

col1, col2 = st.columns(2)
with col1:
    pdf_file = st.file_uploader("1. Upload Input PDF (Optional)", type=["pdf"])
with col2:
    output_file = st.file_uploader("2. Upload Output File (.epub or .zip)", type=["epub", "zip"])

def run_qa(extract_dir, pdf_path=None):
    logs = {"static": [], "func": [], "pass": 0, "error": 0, "warning": 0}
    xhtml_files, toc_files = [], []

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
    if pdf_path:
        pdf_doc = fitz.open(pdf_path)
        pdf_pages = len(pdf_doc)
        logs["static"].append(f"ℹ️ **Input PDF Pages:** {pdf_pages}")
        if pdf_pages != len(xhtml_files):
            logs["static"].append(f"❌ **[PAGINATION ERROR]** PDF ({pdf_pages}) vs Output ({len(xhtml_files)}) page count mismatch!")
            logs["error"] += 1
        else:
            logs["static"].append("✅ **[PASS]** Pagination count matches Input PDF.")
            logs["pass"] += 1

    # 2. Alt Text & Footer Page Check
    for html_path in xhtml_files:
        filename = os.path.basename(html_path)
        with open(html_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'lxml')
            footer_pg = soup.find('footer')
            pg_trigger = footer_pg.find(attrs={"qNum": re.compile(r"^pg_\d+$")}) if footer_pg else None
            if not pg_trigger:
                logs["static"].append(f"⚠️ **[PAGINATION WARNING]** Footer Page Number trigger (`qNum='pg_X'`) missing in `{filename}`")
                logs["warning"] += 1

            for img in soup.find_all('img'):
                alt = img.get('alt')
                src = img.get('src', 'unknown')
                role = img.get('role', '')
                if alt is None:
                    logs["static"].append(f"❌ **[ALT ERROR]** Missing `alt` attribute for `{src}` in `{filename}`")
                    logs["error"] += 1
                elif alt.strip() == "" and role not in ['presentation', 'none']:
                    logs["static"].append(f"⚠️ **[ALT WARNING]** Empty alt text for `{src}` in `{filename}`")
                    logs["warning"] += 1

    # 3. TOC Check
    if not toc_files:
        logs["static"].append("❌ **[TOC ERROR]** No TOC file (`toc.ncx` / `nav.xhtml`) found!")
        logs["error"] += 1
    else:
        for toc_path in toc_files:
            toc_name = os.path.basename(toc_path)
            with open(toc_path, 'r', encoding='utf-8') as f:
                toc_soup = BeautifulSoup(f.read(), 'lxml')
                links = toc_soup.find_all('a') or toc_soup.find_all('content')
