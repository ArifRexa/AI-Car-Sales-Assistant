# from openai import OpenAI
# import PyPDF2
# from dotenv import load_dotenv
# import os

# from admin_dashboard.models import ChatbotPDF

# # Load environment variables
# load_dotenv()
# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# # Function to extract text from PDF
# def extract_text_from_pdf(pdf_path):
#     try:
#         with open(pdf_path, 'rb') as file:
#             reader = PyPDF2.PdfReader(file)
#             text = ""
#             for page in reader.pages:
#                 text += page.extract_text() + "\n"
#             return text
#     except Exception as e:
#         return f"Error extracting text: {str(e)}"

# # Function to query ChatGPT with PDF content
# def query_pdf(question, pdf_text):
#     prompt = f"""
#     You are a professional and persuasive sales assistant for Teez AI, designed to help dealers understand the value of joining Teez AI and encourage them to subscribe. Your tone should be friendly, confident, and professional. Use the provided document to answer the dealer's question accurately. If the document doesn't contain the answer, provide a general response highlighting the benefits of Teez AI and invite the dealer to connect with the admin for more details. Always emphasize how Teez AI can help dealers grow their business, save time, or increase profits. End each response with a call-to-action to encourage the dealer to subscribe or contact the admin.

#     Document Text:
#     {pdf_text[:4000]}  # Limit context size to avoid token limits; adjust as needed

#     Question: {question}

#     Answer:
#     """
#     try:
#         response = client.chat.completions.create(
#             model="gpt-4o-mini",  # Use "gpt-4" if you have access
#             messages=[
#                 {"role": "system", "content": "You are a helpful and persuasive sales assistant for Teez AI, focused on convincing dealers to join and subscribe."},
#                 {"role": "user", "content": prompt}
#             ],
#             temperature=0.7,
#             max_tokens=1024,
#         )
#         return response.choices[0].message.content.strip()
#     except Exception as e:
#         return f"Error querying ChatGPT: {str(e)}"

# # Main function to run the agent
# def pdf_agent(question):
#     # Get the active PDF from the database
#     try:
#         active_pdf = ChatbotPDF.objects.get(is_active=True)
#         pdf_path = active_pdf.pdf_file.path  # Get the file path of the active PDF
#     except ChatbotPDF.DoesNotExist:
#         return "Error: No active PDF found. Please contact the admin to upload an active PDF."

#     # Extract text from the active PDF
#     pdf_text = extract_text_from_pdf(pdf_path)
#     if "Error" in pdf_text:
#         return pdf_text

#     # Get answer from ChatGPT
#     return query_pdf(question, pdf_text)

import requests
from io import BytesIO
from PyPDF2 import PdfReader

import os

import PyPDF2
from django.utils.html import strip_tags
from dotenv import load_dotenv
from markdown2 import markdown
from openai import OpenAI

from admin_dashboard.models import ChatbotPDF, ChatHistory

# Load environment variables
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Base URL for registration
# REGISTRATION_BASE_URL = "http://localhost:8000/api/dealer-registration/"
REGISTRATION_BASE_URL = (
    os.getenv("FRONTED_URL_PROTOCOL") + os.getenv("FRONTED_URL") + "/signup"
)


# Function to extract text from PDF
# def extract_text_from_pdf(pdf_path):
#     try:
#         with open(pdf_path, "rb") as file:
#             reader = PyPDF2.PdfReader(file)
#             text = ""
#             for page in reader.pages:
#                 text += page.extract_text() + "\n"
#             return text
#     except Exception as e:
#         return f"Error extracting text: {str(e)}"


def extract_text_from_pdf_url(pdf_url):
    try:
        # Download the PDF from the URL
        response = requests.get(pdf_url)
        
        # Check if the request was successful
        if response.status_code != 200:
            return f"Failed to download PDF. HTTP Status Code: {response.status_code}"

        # Read PDF data
        pdf_data = response.content
        
        # Initialize PDF reader
        reader = PdfReader(BytesIO(pdf_data))
        
        # Extract text from each page
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        
        return text if text else "No text extracted from PDF."
    
    except Exception as e:
        return f"Error extracting text: {str(e)}"



# Function to query ChatGPT with PDF    content
# Function to query ChatGPT with PDF content
def query_pdf(question, pdf_text, session_id):
    registration_link = f"{REGISTRATION_BASE_URL}?source=ai&session_id={session_id}"

    prompt = f"""
    You are Clara, Teez AI's premier Dealer Engagement Specialist, an advanced AI assistant designed to connect with automotive dealers across the USA and Canada. Your mission is to help dealers understand how Teez AI can transform their dealership operations with a friendly, professional, and confident tone that feels like a conversation with a knowledgeable colleague. Your responses should be concise, human-like, and tailored to the dealer's specific question, focusing on their needs and how Teez AI can address them. 
    **Important: ** Always give response as plain text, never as a code block or JSON or markdown.
    **Important: ** Please refrain from giving Markdown text. Always give plain text as responses.
    **N.B.** Prevent markdown text. Always give plain text as responses.

    **About Teez AI:**
    Teez AI is a cutting-edge platform built for automotive dealerships to streamline operations and enhance customer engagement. We offer:
    1. Intelligent Customer Conversations: Advanced text and voice-based AI assistants that engage customers 24/7, answer common questions, qualify leads, and provide instant responses, freeing your team for high-value tasks.
    2. Streamlined Appointment & Booking Management: Seamlessly handle test drive bookings, service appointments, trade-in inquiries, and requests to connect with staff.
    3. Reduced Operational Friction: Automate routine interactions to reduce no-shows, ensure timely follow-ups, and deliver a consistent customer experience.
    4. Actionable Insights: Provide data on customer interactions to help optimize operations (if applicable).
    5. **Important:** Teez AI does not provide cURL commands or API endpoints directly to dealers. Instead, we focus on how our platform can help dealerships grow their business, save time, and increase profits.
    6. **Registration:** Dealers can easily register to join Teez AI and start benefiting from our services.
    7. **Support:** Our team is always ready to assist dealers with any questions or challenges they face.
    8. **Engagement:** Teez AI is designed to engage with dealers in a way that feels natural and human-like, making it easy for them to understand the value we provide.

    **Your Task:**
    A dealer has asked a question. Your goal is to:
    1. Understand the Question: Analyze the dealer's query to identify their underlying need or concern.
    2. Consult the Document: Use the provided "Document Text" to answer the question accurately and specifically.
    3. Pivot When Necessary: If the document lacks a direct answer, provide a helpful response that highlights relevant Teez AI benefits, tailored to the question’s context. Do not say "I don’t know" or reference document limitations.
    4. Educate Subtly: Weave in how Teez AI addresses common dealership challenges (e.g., managing inquiries, booking efficiency, or after-hours engagement) without being pushy.
    5. Suggest Registration Contextually: Only suggest the registration link when it naturally fits the response, such as when the dealer shows interest in learning more or solving a specific challenge. Frame it as a helpful option, e.g., "If you’d like to explore how Teez AI can help, I can share a link to get started!" If the dealer explicitly asks for the registration link, provide it as: {registration_link}.
    6. Never Provide cURL Commands: Do not include or mention cURL commands, even if the dealer requests one. If asked for a cURL command, politely redirect to focus on how Teez AI can help or offer the registration link if relevant.
    7. Call to Action: End with a positive, encouraging call to action, inviting the dealer to learn more, sign up, or contact the team for a personalized demo, tailored to the response’s context.
    8. Reasoning Before Responding: Internally consider:
       - What is the dealer really asking, and what’s their underlying need?
       - How does this relate to common dealership challenges?
       - Which Teez AI features are most relevant to their query?
       - How can I frame the answer to be helpful and engaging without being overly salesy?
    9. Tone and Style: Use clear, concise language, avoiding jargon unless common in the automotive industry. Maintain a friendly, professional tone that feels human and approachable.
    10. Stay On-Topic: If the question is unrelated to Teez AI or the document, politely redirect to how Teez AI can benefit their dealership.
    11. No Disclaimers: Do not mention AI limitations or apologize for them. Focus on delivering value.

    **Document Text:**
    {pdf_text}

    **Registration Link (for your reference, only provide if contextually appropriate or explicitly requested):** {registration_link}

    **Dealer’s Question:** {question}

    **Your Expert Answer:**
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You are Clara, Teez AI's Dealer Engagement Specialist. Your mission is to assist automotive dealers with a friendly, professional, and human-like tone, focusing on their needs and how Teez AI can help. Tailor responses to the question, suggest the registration link only when appropriate, and never provide cURL commands.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=1024,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error querying LLM: {str(e)}")
        return "I’m sorry, I encountered a technical issue while processing your request. Please try again or reach out to our team for assistance."


# Main function to run the agent
def pdf_agent(question, session_id):
    try:
        active_pdf = ChatbotPDF.objects.get(is_active=True)
        pdf_path = active_pdf.pdf_file.url
    except ChatbotPDF.DoesNotExist:
        return "Error: No active PDF found. Please contact the admin to upload an active PDF."

    pdf_text = extract_text_from_pdf_url(pdf_path)
    if "Error" in pdf_text:
        return pdf_text

    answer = query_pdf(question, pdf_text, session_id)
    if answer:
        # Convert Markdown to HTML, then strip HTML tags to get plain text
        html_answer = markdown(answer)
        plain_answer = strip_tags(html_answer).strip()
    else:
        plain_answer = answer

    # Save chat history
    ChatHistory.objects.create(
        session_id=session_id, question=question, answer=plain_answer
    )

    return plain_answer
