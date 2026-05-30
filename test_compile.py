import os
import tarfile
import requests

tex_file = "programa_necessidades.tex"
tar_path = "temp.tar.gz"

with tarfile.open(tar_path, "w:gz") as tar:
    tar.add(tex_file, arcname=tex_file)
    
url = "https://latexonline.cc/data"
params = {
    "target": tex_file,
    "command": "pdflatex"
}

print("Sending request...")
try:
    with open(tar_path, "rb") as f:
        files = {"file": f}
        # Add timeout to prevent hanging
        response = requests.post(url, params=params, files=files, timeout=60)
        
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        with open("programa_necessidades.pdf", "wb") as f_out:
            f_out.write(response.content)
        print("Success! PDF written.")
    else:
        print("Failed:")
        print(response.text[:2000])
except Exception as e:
    print(f"Error: {e}")
finally:
    if os.path.exists(tar_path):
        os.remove(tar_path)
