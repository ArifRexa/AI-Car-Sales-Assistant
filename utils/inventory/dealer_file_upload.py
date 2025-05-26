import fitz  # PyMuPDF
from docx import Document
import io
import pandas as pd


def extract_text_from_pdf(pdf_file) -> str:
    """
    Extracts text from a PDF file using PyMuPDF (fitz).
    """
    try:
        # doc = fitz.open(pdf_path)
        # text = "\n".join(page.get_text("text") for page in doc)

        doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
        text = "\n".join(page.get_text("text") for page in doc)

        if not text.strip():
            raise ValueError("No text found in PDF. It might be a scanned PDF.")

        return text
    except Exception as e:
        raise ValueError(f"Error extracting text from PDF: {str(e)}")


def extract_text_from_txt(txt_file) -> str:
    """
    Reads and returns the content of a TXT file.
    """
    # try:
    #     with open(txt_path, "r", encoding="utf-8") as file:
    #         text = file.read().strip()
    #         return text if text else "No text found in TXT file."
    # except Exception as e:
    #     raise ValueError(f"Error reading TXT file: {str(e)}")

    try:
        text = txt_file.read().decode("utf-8").strip()
        return text if text else "No text found in TXT file."
    except Exception as e:
        raise ValueError(f"Error reading TXT file: {str(e)}")


def extract_text_from_docx(docx_file) -> str:
    """
    Extracts text from a DOCX file, including paragraphs and tables.
    """
    try:
        doc = Document(io.BytesIO(docx_file.read()))  # Read DOCX from memory
        text_content = []

        # Extract text from paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                text_content.append(para.text.strip())

        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = [
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                ]
                if row_text:
                    text_content.append(" | ".join(row_text))

        extracted_text = "\n".join(text_content)

        return (
            extracted_text if extracted_text.strip() else "No text found in DOCX file."
        )
    except Exception as e:
        raise ValueError(f"Error extracting text from DOCX: {str(e)}")


def extract_text_from_excel(excel_file) -> str:
    """
    Extracts text from an uploaded XLSX or XLS file.
    """
    try:
        df = pd.read_excel(io.BytesIO(excel_file.read()))  # Read Excel file from memory
        text = df.to_string(
            index=False, header=False
        )  # Convert to readable text format

        return text if text.strip() else "No text found in Excel file."
    except Exception as e:
        raise ValueError(f"Error extracting text from Excel file: {str(e)}")
    
def extract_text_from_csv(csv_file) -> str:
    """
    Extracts text from an uploaded CSV file.
    """
    try:
        df = pd.read_csv(io.BytesIO(csv_file.read()))  # Read CSV file from memory
        text = df.to_string(index=False, header=False)  # Convert to readable text format

        return text if text.strip() else "No text found in CSV file."
    except Exception as e:
        raise ValueError(f"Error extracting text from CSV file: {str(e)}")
