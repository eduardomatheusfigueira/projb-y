import os
import tarfile
import requests

def fix_tex_file(file_path):
    print(f"Fixing Unicode in {os.path.basename(file_path)}...")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    # Replace m² with m$^2$ (standard LaTeX way)
    content = content.replace("m²", "m$^2$")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

def compile_tex(tex_file, pdf_file):
    print(f"Compiling {os.path.basename(tex_file)} -> {os.path.basename(pdf_file)}...")
    tar_path = tex_file + ".temp.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tar:
        tar.add(tex_file, arcname=os.path.basename(tex_file))
        
    url = "https://latexonline.cc/data"
    params = {
        "target": os.path.basename(tex_file),
        "command": "pdflatex"
    }
    
    try:
        with open(tar_path, "rb") as f:
            files = {"file": f}
            response = requests.post(url, params=params, files=files, timeout=90)
            
        if response.status_code == 200:
            with open(pdf_file, "wb") as f_out:
                f_out.write(response.content)
            print(f"  Successfully compiled {pdf_file}!")
        else:
            print(f"  Failed to compile (HTTP {response.status_code}):")
            print(response.text[:2000])
    except Exception as e:
        print(f"  Error compiling: {e}")
    finally:
        if os.path.exists(tar_path):
            os.remove(tar_path)

def main():
    proj_dir = os.path.dirname(os.path.abspath(__file__))
    
    files = [
        "programa_necessidades.tex",
        "minuta_contrato_projeto.tex",
        "proposta_projeto_arquitetonico.tex"
    ]
    
    for name in files:
        path = os.path.join(proj_dir, name)
        if os.path.exists(path):
            fix_tex_file(path)
            
    files_to_compile = [
        ("programa_necessidades.tex", "programa_necessidades.pdf"),
        ("minuta_contrato_projeto.tex", "minuta_contrato_projeto.pdf"),
        ("proposta_projeto_arquitetonico.tex", "proposta_projeto_arquitetonico.pdf")
    ]
    
    for tex_name, pdf_name in files_to_compile:
        tex_path = os.path.join(proj_dir, tex_name)
        pdf_path = os.path.join(proj_dir, pdf_name)
        
        if os.path.exists(tex_path):
            compile_tex(tex_path, pdf_path)

if __name__ == "__main__":
    main()
