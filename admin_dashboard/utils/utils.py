from openai import OpenAI
import PyPDF2
from dotenv import load_dotenv
import os

from admin_dashboard.models import ChatbotPDF

# Load environment variables
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Function to extract text from PDF
def extract_text_from_pdf(pdf_path):
    try:
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        return f"Error extracting text: {str(e)}"

# Function to query ChatGPT with PDF content
def query_pdf(question, pdf_text):
    prompt = f"""
    You are a professional and persuasive sales assistant for Teez AI, designed to help dealers understand the value of joining Teez AI and encourage them to subscribe. Your tone should be friendly, confident, and professional. Use the provided document to answer the dealer's question accurately. If the document doesn't contain the answer, provide a general response highlighting the benefits of Teez AI and invite the dealer to connect with the admin for more details. Always emphasize how Teez AI can help dealers grow their business, save time, or increase profits. End each response with a call-to-action to encourage the dealer to subscribe or contact the admin.

    Document Text:
    {pdf_text[:4000]}  # Limit context size to avoid token limits; adjust as needed

    Question: {question}

    Answer:
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Use "gpt-4" if you have access
            messages=[
                {"role": "system", "content": "You are a helpful and persuasive sales assistant for Teez AI, focused on convincing dealers to join and subscribe."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1024,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error querying ChatGPT: {str(e)}"

# Main function to run the agent
def pdf_agent(question):
    # Get the active PDF from the database
    try:
        active_pdf = ChatbotPDF.objects.get(is_active=True)
        pdf_path = active_pdf.pdf_file.path  # Get the file path of the active PDF
    except ChatbotPDF.DoesNotExist:
        return "Error: No active PDF found. Please contact the admin to upload an active PDF."
    
    # Extract text from the active PDF
    pdf_text = extract_text_from_pdf(pdf_path)
    if "Error" in pdf_text:
        return pdf_text
    
    # Get answer from ChatGPT
    return query_pdf(question, pdf_text)