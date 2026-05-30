import fitz  # PyMuPDF
import os
import sys

# Ensure UTF-8 output for console printing on Windows
if sys.platform.startswith('win'):
    sys.stdout.reconfigure(encoding='utf-8')

def format_table_as_md(table_data):
    if not table_data:
        return ""
    
    # Clean cell values
    cleaned_rows = []
    for row in table_data:
        cleaned_row = [str(cell).strip().replace("\n", " ") if cell is not None else "" for cell in row]
        cleaned_rows.append(cleaned_row)
        
    num_cols = max(len(row) for row in cleaned_rows)
    
    # Pad all rows to have the same number of columns
    for row in cleaned_rows:
        if len(row) < num_cols:
            row.extend([""] * (num_cols - len(row)))
            
    header = cleaned_rows[0]
    md_lines = []
    md_lines.append("| " + " | ".join(header) + " |")
    md_lines.append("| " + " | ".join(["---"] * num_cols) + " |")
    
    for row in cleaned_rows[1:]:
        md_lines.append("| " + " | ".join(row) + " |")
        
    return "\n".join(md_lines)

def sort_page_items(items):
    if not items:
        return []
    
    # Sort primarily by y0 (vertical top)
    items.sort(key=lambda x: x["y"])
    
    # Group items into visual rows where y difference is small (<= 12 points)
    # so they are sorted left-to-right within that row.
    rows = []
    current_row = [items[0]]
    for item in items[1:]:
        avg_y = sum(x["y"] for x in current_row) / len(current_row)
        if abs(item["y"] - avg_y) <= 12:
            current_row.append(item)
        else:
            current_row.sort(key=lambda x: x["x"])
            rows.append(current_row)
            current_row = [item]
            
    current_row.sort(key=lambda x: x["x"])
    rows.append(current_row)
    
    # Flatten
    sorted_items = []
    for row in rows:
        sorted_items.extend(row)
    return sorted_items

def convert_pdf_to_md(pdf_path, md_path):
    print(f"Opening: {os.path.basename(pdf_path)}...")
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    
    md_pages = []
    
    for page_idx in range(total_pages):
        page = doc[page_idx]
        print(f"  Processing page {page_idx + 1}/{total_pages}...", end="\r")
        
        # 1. Extract tables
        try:
            tabs = page.find_tables()
            tables = tabs.tables
        except Exception as e:
            # Fallback if table extraction fails on some page layout
            tables = []
            
        table_bboxes = [fitz.Rect(t.bbox) for t in tables]
        
        # 2. Extract text blocks
        blocks = page.get_text("blocks")
        
        items = []
        
        # Add tables to items
        for t in tables:
            bbox = fitz.Rect(t.bbox)
            items.append({
                "type": "table",
                "bbox": bbox,
                "y": bbox.y0,
                "x": bbox.x0,
                "data": t.extract()
            })
            
        # Add text blocks to items (excluding table intersections)
        for block in blocks:
            x0, y0, x1, y1, text, block_no, block_type = block
            if block_type != 0:  # Skip image blocks
                continue
                
            block_rect = fitz.Rect(x0, y0, x1, y1)
            block_area = block_rect.width * block_rect.height
            if block_area <= 0:
                continue
                
            # Calculate intersection ratio with all tables
            total_intersection = 0.0
            for t_bbox in table_bboxes:
                intersect = block_rect & t_bbox
                if intersect.is_valid and not intersect.is_empty:
                    total_intersection += intersect.width * intersect.height
                    
            overlap_ratio = total_intersection / block_area
            
            # If the text block is mostly inside table boundaries, skip it
            if overlap_ratio <= 0.4:
                items.append({
                    "type": "text",
                    "bbox": block_rect,
                    "y": y0,
                    "x": x0,
                    "text": text.strip()
                })
                
        # Sort all elements preserving logical row-by-row, column-by-column layout
        sorted_items = sort_page_items(items)
        
        # Construct Markdown for page
        page_md_lines = []
        page_md_lines.append(f"<!-- PAGE {page_idx + 1} -->")
        
        for item in sorted_items:
            if item["type"] == "text":
                text = item["text"]
                if text:
                    page_md_lines.append(text)
                    page_md_lines.append("")  # paragraph separator
            elif item["type"] == "table":
                tbl_md = format_table_as_md(item["data"])
                if tbl_md:
                    page_md_lines.append(tbl_md)
                    page_md_lines.append("")  # table separator
                    
        md_pages.append("\n".join(page_md_lines))
        
    print(f"  Completed extraction of {total_pages} pages. Saving...")
    
    # Join pages with clean line breaks and document separator
    document_md = "\n\n---\n\n".join(md_pages)
    
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(document_md)
        
    print(f"Saved: {os.path.basename(md_path)}\n")

def main():
    if len(sys.argv) > 1:
        workspace_dir = sys.argv[1]
    else:
        workspace_dir = os.path.dirname(os.path.abspath(__file__))
    
    if not os.path.exists(workspace_dir):
        print(f"Directory not found: {workspace_dir}")
        return
        
    pdf_files = [f for f in os.listdir(workspace_dir) if f.lower().endswith(".pdf")]
    
    if not pdf_files:
        print(f"No PDF files found in directory: {workspace_dir}")
        return
        
    print(f"Found {len(pdf_files)} PDF files to convert in {workspace_dir}.\n")
    
    for filename in pdf_files:
        pdf_path = os.path.join(workspace_dir, filename)
        md_filename = os.path.splitext(filename)[0] + ".md"
        md_path = os.path.join(workspace_dir, md_filename)
        
        try:
            convert_pdf_to_md(pdf_path, md_path)
        except Exception as e:
            print(f"Error converting {filename}: {e}\n")
            
    print("All conversions completed!")

if __name__ == "__main__":
    main()
