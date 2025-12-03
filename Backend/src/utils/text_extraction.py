from PyPDF2 import PdfReader
from pdf2image import convert_from_path
import pytesseract

def extract_text(file_path):
    """Extract text from .txt, .csv, .json"""
    if file_path.endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()[:2000]
    
    elif file_path.endswith('.csv'):
        import csv
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            reader = csv.reader(f)
            content = '\n'.join([','.join(row) for row in reader])
            return content[:2000]
    
    elif file_path.endswith('.json'):
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()[:2000]
        
    elif file_path.endswith('.pdf'):
        try:
            reader = PdfReader(file_path)
            content = ""
            for page in reader.pages:
                text = page.extract_text() or ""
                content += text
                if len(content) >= 2000:
                    return content[:2000]
        except:
            content = ""

        # OCR fallback si texte vide
        if not content.strip():

            pages = convert_from_path(file_path)
            for img in pages:
                text = pytesseract.image_to_string(img)
                content += text
                if len(content) >= 2000:
                    break

        return content[:2000]
    
    else:
        raise ValueError(f"Unsupported format: {file_path}")



if __name__ == "__main__":
    # Test text extraction
    file = "C:/Users/hp/Documents/INDIA/S5/Cyber Sec/notes cybersecurité_SEKAL.pdf"
    
   
    try:
        text = extract_text(file)
        print(f"\nExtracted from {file}:\n{text[:500]}...\n")
    except Exception as e:
        print(f"Error extracting from {file}: {e}")
