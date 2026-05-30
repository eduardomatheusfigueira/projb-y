import os
import re
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright

# Premium CSS stylesheet for A4 PDF documents
PREMIUM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

@page {
    size: A4;
    margin: 25mm 20mm 25mm 20mm;
    @bottom-right {
        content: counter(page);
        font-family: 'Inter', sans-serif;
        font-size: 9pt;
        color: #777777;
    }
}

body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.6;
    color: #2D3748;
    background-color: #FFFFFF;
}

h1, h2, h3, h4 {
    font-family: 'Inter', sans-serif;
    color: #1A202C;
    font-weight: 700;
    margin-top: 24px;
    margin-bottom: 12px;
    page-break-after: avoid;
}

h1 {
    font-size: 20pt;
    border-bottom: 1px solid #E2E8F0;
    padding-bottom: 8px;
    margin-top: 0;
    margin-bottom: 24px;
    color: #0F172A;
}

h2 {
    font-size: 14pt;
    border-bottom: 1px solid #EDF2F7;
    padding-bottom: 6px;
    margin-top: 32px;
    color: #1E293B;
}

h3 {
    font-size: 11.5pt;
    margin-top: 20px;
    color: #334155;
}

p {
    margin-top: 0;
    margin-bottom: 14px;
    text-align: justify;
}

ul, ol {
    margin-top: 0;
    margin-bottom: 16px;
    padding-left: 24px;
}

li {
    margin-bottom: 6px;
}

/* Styled Tables */
table {
    width: 100%;
    border-collapse: collapse;
    margin: 20px 0;
    font-size: 9.5pt;
    page-break-inside: avoid;
}

th, td {
    padding: 10px 12px;
    text-align: left;
    border-bottom: 1px solid #E2E8F0;
}

th {
    background-color: #F8FAFC;
    color: #334155;
    font-weight: 600;
    border-top: 1px solid #E2E8F0;
    border-bottom: 2px solid #CBD5E1;
}

tr:nth-child(even) {
    background-color: #F8FAFC;
}

/* Callout Boxes / Blockquotes */
blockquote {
    margin: 18px 0;
    padding: 12px 18px;
    border-left: 4px solid #CBD5E1;
    background-color: #F8FAFC;
    border-radius: 0 6px 6px 0;
    page-break-inside: avoid;
}

blockquote p {
    margin: 0;
}

/* Custom Alert Boxes mapped from GitHub Markdown */
.alert {
    padding: 14px 18px;
    margin: 18px 0;
    border-left: 4px solid;
    border-radius: 0 6px 6px 0;
    page-break-inside: avoid;
}

.alert-title {
    font-weight: 600;
    margin-bottom: 6px;
    font-size: 10pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.alert-note {
    border-left-color: #2563EB;
    background-color: #EFF6FF;
    color: #1E40AF;
}
.alert-note .alert-title { color: #1D4ED8; }

.alert-tip {
    border-left-color: #16A34A;
    background-color: #F0FDF4;
    color: #166534;
}
.alert-tip .alert-title { color: #15803D; }

.alert-important {
    border-left-color: #7C3AED;
    background-color: #F5F3FF;
    color: #5B21B6;
}
.alert-important .alert-title { color: #6D28D9; }

.alert-warning {
    border-left-color: #D97706;
    background-color: #FEF3C7;
    color: #92400E;
}
.alert-warning .alert-title { color: #B45309; }

.alert-caution {
    border-left-color: #DC2626;
    background-color: #FEF2F2;
    color: #991B1B;
}
.alert-caution .alert-title { color: #B91C1C; }

/* Sign-off sections */
hr {
    border: 0;
    border-top: 1px solid #E2E8F0;
    margin: 30px 0;
}

/* Page Break Helper */
.page-break {
    page-break-before: always;
}

/* Formatting for lines and signature layout */
.signature-section {
    margin-top: 40px;
    page-break-inside: avoid;
}
"""

def parse_github_alerts(html_content):
    """
    Translates GitHub-style blockquote alerts:
    > [!NOTE]
    > message
    into styled div blocks.
    """
    # Pattern to match blockquotes containing alerts
    pattern = r'<blockquote>\s*<p>\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*<br\s*/?>\s*(.*?)</p>\s*</blockquote>'
    
    def replace_alert(match):
        alert_type = match.group(1).upper()
        content = match.group(2).strip()
        alert_class = f"alert alert-{alert_type.lower()}"
        return f'<div class="{alert_class}"><div class="alert-title">{alert_type}</div><p>{content}</p></div>'
    
    # Also handle standard multiline replacements if p contains alert without immediately closing
    html_content = re.sub(pattern, replace_alert, html_content, flags=re.DOTALL | re.IGNORECASE)
    
    # Fallback pattern for alerts that span multiple paragraphs inside blockquote
    pattern_multi = r'<blockquote>\s*<p>\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\](.*?)</p>\s*(.*?)\s*</blockquote>'
    def replace_alert_multi(match):
        alert_type = match.group(1).upper()
        first_line = match.group(2).strip()
        rest = match.group(3).strip()
        alert_class = f"alert alert-{alert_type.lower()}"
        
        # Clean rest of blockquote tags if any
        rest_cleaned = rest.replace('<blockquote>', '').replace('</blockquote>', '')
        
        full_content = ""
        if first_line:
            full_content += f"<p>{first_line}</p>"
        if rest_cleaned:
            full_content += rest_cleaned
            
        return f'<div class="{alert_class}"><div class="alert-title">{alert_type}</div>{full_content}</div>'
        
    html_content = re.sub(pattern_multi, replace_alert_multi, html_content, flags=re.DOTALL | re.IGNORECASE)
    
    return html_content

def clean_html_signatures(html_content):
    """
    Improves signature and line layout for PDF printing.
    """
    # Replace horizontal line followed by CONTRATANTE/CONTRATADO
    html_content = html_content.replace('________________________________________________<br>\n**CONTRATANTE**', 
        '<div class="signature-section"><p>________________________________________________</p><p><strong>CONTRATANTE</strong></p></div>')
    html_content = html_content.replace('________________________________________________<br>\n**CONTRATADO**', 
        '<div class="signature-section"><p>________________________________________________</p><p><strong>CONTRATADO</strong></p></div>')
    return html_content

def convert_md_to_pdf(md_path, pdf_path):
    print(f"Converting: {os.path.basename(md_path)} -> {os.path.basename(pdf_path)}")
    
    # Read Markdown
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()
        
    # Convert Markdown to HTML
    md_parser = MarkdownIt()
    # Enable tables plugin if needed, markdown-it-py has table parsing by default or we can trust raw rendering
    html_body = md_parser.render(md_text)
    
    # Post-process HTML for styling
    html_body = parse_github_alerts(html_body)
    html_body = clean_html_signatures(html_body)
    
    # Wrap in full HTML document with styling
    full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{os.path.splitext(os.path.basename(md_path))[0]}</title>
    <style>
        {PREMIUM_CSS}
    </style>
</head>
<body>
    {html_body}
</body>
</html>
"""
    
    # Save temporary HTML file
    temp_html_path = md_path + ".temp.html"
    with open(temp_html_path, "w", encoding="utf-8") as f:
        f.write(full_html)
        
    # Render PDF using Playwright
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            # Navigate to the local file
            file_url = f"file:///{os.path.abspath(temp_html_path).replace(os.sep, '/')}"
            page.goto(file_url)
            
            # Wait for any font loads or animations
            page.wait_for_timeout(500)
            
            # Print to PDF
            page.pdf(
                path=pdf_path,
                format="A4",
                margin={"top": "20mm", "bottom": "20mm", "left": "20mm", "right": "20mm"},
                display_header_footer=True,
                header_template="<span></span>",
                footer_template='<div style="font-family: \'Inter\', sans-serif; font-size: 8pt; color: #777777; width: 100%; text-align: right; padding-right: 20mm;"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                print_background=True
            )
            browser.close()
            print("  Successfully generated PDF!")
    finally:
        # Clean up temporary HTML
        if os.path.exists(temp_html_path):
            os.remove(temp_html_path)

def main():
    proj_dir = os.path.dirname(os.path.abspath(__file__))
    
    files_to_convert = [
        ("programa_necessidades.md", "programa_necessidades.pdf"),
        ("minuta_contrato_projeto.md", "minuta_contrato_projeto.pdf"),
        ("proposta_projeto_arquitetonico.md", "proposta_projeto_arquitetonico.pdf")
    ]
    
    for md_name, pdf_name in files_to_convert:
        md_path = os.path.join(proj_dir, md_name)
        pdf_path = os.path.join(proj_dir, pdf_name)
        
        if os.path.exists(md_path):
            try:
                convert_md_to_pdf(md_path, pdf_path)
            except Exception as e:
                print(f"Error converting {md_name}: {e}")
        else:
            print(f"File not found: {md_name}")

if __name__ == "__main__":
    main()
