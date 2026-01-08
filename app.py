import cv2
import numpy as np
from pdf2image import convert_from_path
import easyocr
import pandas as pd

reader = easyocr.Reader(['pt'], gpu=False)

pdf_file = "Lista de Clientes com Procuracao. Cajamar.pdf"
pages = convert_from_path(pdf_file, poppler_path=r"C:\poppler\Library\bin")

todas_tabelas = []

for idx, page in enumerate(pages):
    print(f"Processando página {idx+1}/{len(pages)}...")
    img = np.array(page)

    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    _, bin_img = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY_INV)

    # Detecta linhas horizontais e verticais
    horizontais = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
    verticais = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 20))

    hor_lines = cv2.morphologyEx(bin_img, cv2.MORPH_OPEN, horizontais)
    ver_lines = cv2.morphologyEx(bin_img, cv2.MORPH_OPEN, verticais)

    table_mask = cv2.add(hor_lines, ver_lines)

    # Encontrar contornos (células)
    contours, _ = cv2.findContours(table_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    cells = []

    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        if w > 30 and h > 10:  # filtra pequenos ruídos
            cells.append((x, y, w, h))

    # Ordena linhas por coordenada Y, colunas por X
    cells = sorted(cells, key=lambda b: (b[1], b[0]))
    
    # OCR célula por célula
    pagina_dados = []
    linha_atual = -1
    linha_texto = []
    

    for x, y, w, h in cells:
        if y > linha_atual + 10:
            if linha_texto:
                pagina_dados.append(linha_texto)
            linha_texto = []
            linha_atual = y
        roi = img[y:y+h, x:x+w]
        resultado = reader.readtext(roi, detail=0)
        linha_texto.append(" ".join(resultado) if resultado else "")

    if linha_texto:
        pagina_dados.append(linha_texto)
        
    todas_tabelas.extend(pagina_dados)

# Salvar Excel
df = pd.DataFrame(todas_tabelas)
df.to_excel("resultado_tabela.xlsx", index=False)

print("Excel estruturado gerado → resultado_tabela.xlsx")
