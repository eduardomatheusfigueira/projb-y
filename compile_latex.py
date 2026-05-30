import os
import tarfile
import requests

def compile_tex(tex_file, pdf_file):
    print(f"Compiling {tex_file} -> {pdf_file}...")
    
    # Create a temporary tar.gz containing only the target tex file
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
            response = requests.post(url, params=params, files=files, stream=True)
            
        if response.status_code == 200:
            with open(pdf_file, "wb") as f_out:
                for chunk in response.iter_content(chunk_size=8192):
                    f_out.write(chunk)
            print(f"  Successfully compiled {pdf_file}!")
        else:
            print(f"  Failed to compile (HTTP {response.status_code}):")
            # If compile failed, the response contains compilation logs
            print(response.text[:2000])
    except Exception as e:
        print(f"  Error compiling: {e}")
    finally:
        if os.path.exists(tar_path):
            os.remove(tar_path)

def main():
    proj_dir = os.path.dirname(os.path.abspath(__file__))
    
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
        else:
            print(f"File not found: {tex_name}")

if __name__ == "__main__":
    main()
