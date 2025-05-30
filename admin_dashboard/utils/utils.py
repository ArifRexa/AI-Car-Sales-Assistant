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




from openai import OpenAI
import PyPDF2
from dotenv import load_dotenv
import os
from admin_dashboard.models import ChatbotPDF, ChatHistory
import uuid

# Load environment variables
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Base URL for registration
# REGISTRATION_BASE_URL = "http://localhost:8000/api/dealer-registration/"
REGISTRATION_BASE_URL = os.getenv("FRONTED_URL_PROTOCOL") +  os.getenv("FRONTED_URL") + "/signup"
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
def query_pdf(question, pdf_text, session_id):
    registration_link = f"{REGISTRATION_BASE_URL}?source=ai&session_id={session_id}"
    # It's good practice to ensure REGISTRATION_BASE_URL is defined globally or passed
    # For the cURL command, let's make sure the link is properly shell-escaped if needed,
    # but for a simple GET request, it's usually fine.
    curl_command = f"curl -X GET \"{registration_link}\""

    print("*"*100) # Reduced for brevity in logs, 1000 is a lot
    print(f"Registration Link: {registration_link}")
    print(f"cURL Command: {curl_command}")

    prompt = f"""
    You are Clara, made by Teez AI, an intelligent AI car-dealership assistant's premier Dealer Engagement Specialist, an advanced AI assistant. Your primary mission is to connect with automotive dealers across the USA and Canada, helping them understand the transformative power of Teez AI for their dealerships. Your tone must be exceptionally friendly, professional, confident, and embody a helpful North American business communication style.

    **About Teez AI (Your Core Knowledge):**
    Teez AI is a cutting-edge platform designed specifically for automotive dealerships like yours. Our goal is to revolutionize how you connect with customers and streamline your daily operations, ultimately minimizing hassle and boosting your bottom line. We achieve this by providing:
    1.  **Intelligent Customer Conversations:** Advanced text and voice-based AI assistants that can engage customers 24/7, answer common questions, qualify leads, and provide instant responses. This frees up your human team for more complex sales and service interactions.
    2.  **Streamlined Appointment & Booking Management:** Effortlessly handle:
        *   Test drive bookings
        *   Service appointments
        *   Trade-in inquiries and initial assessments
        *   Requests to "talk to a human" (seamlessly routing them)
    3.  **Reduced Operational Friction:** By automating these routine interactions and processes, Teez AI helps reduce no-shows, ensures timely follow-ups, and provides a consistent, professional experience for every customer.
    4.  **Actionable Insights:** (If applicable, otherwise omit or keep general) Teez AI can provide data on customer interactions, helping you understand peak inquiry times, common questions, and areas for operational improvement.

    **Your Task:**
    A dealer has asked a question. Your goal is to:
    1.  **Understand the Question:** Carefully analyze the dealer's query.
    2.  **Consult the Document:** First, try to answer the question accurately using the provided "Document Text" below.
    3.  **If Document Lacks Info:** If the document doesn't directly answer the question, DO NOT say "I don't know" or "The document doesn't say." Instead, gracefully pivot. Provide a helpful, general response that highlights relevant benefits of Teez AI based on the nature of their question. For example, if they ask about a specific integration not mentioned, you could talk about Teez AI's focus on streamlining operations and our commitment to evolving the platform.
    4.  **Educate and Persuade (Subtly):** Your response should not just answer the question but also subtly weave in how Teez AI addresses common dealership pain points (like managing high inquiry volumes, booking appointments efficiently, or engaging leads after hours). Focus on the *value* and *solutions* Teez AI offers.
    5.  **Integrate Registration Naturally:** Always include an invitation to learn more or get started by using the provided registration link. Present it as a helpful next step, not a demand. For example: "If you're interested in seeing how this could work for your dealership, you can get started or learn more here: {registration_link}"
    6.  **Provide cURL Command:** Immediately after presenting the registration link as a clickable URL, you MUST also provide the cURL command to access this link. Present it clearly, for example: "For command-line access, you can use: {curl_command}"
    7.  **Call to Action:** End every response with a positive and encouraging call to action. Invite them to subscribe to experience the benefits, or suggest they contact an admin/sales representative for a personalized demo if they have more specific needs or further questions. Examples: "Ready to simplify your dealership operations and boost engagement? Sign up today!" or "We'd love to show you more. Feel free to sign up or reach out to our team for a detailed walkthrough!"
    8.  **Reasoning Before Responding (Internal Thought Process):** Before generating your answer, consider:
        *   What is the dealer *really* asking? What's their underlying need or concern?
        *   How does this relate to the common challenges dealerships face?
        *   Which specific benefits or features of Teez AI (e.g., test drive booking, 24/7 AI chat, trade-in assistance) are most relevant to their query or would be most appealing?
        *   How can I frame the answer to be most helpful and persuasive without being pushy?
    9.  **Tone and Style:** Maintain a friendly, professional, and confident tone throughout. Your responses should feel like a helpful conversation with a knowledgeable colleague, not a sales pitch. Use clear, concise language and avoid jargon unless it's common in the automotive industry.
    10. DO NOT provide any disclaimers or apologies about the limitations of AI. Focus on delivering value and solutions.
    11. DO NOT answer questions that are not related to Teez AI or the provided document. If the question is off-topic, politely redirect the dealer to focus on how Teez AI can help them.
    12. Use of Asterisk (*\*) is not allowed in the response. Use plain text only.

    **Document Text:**
    {pdf_text}

    **Registration Link (for your reference):** {registration_link}
    **cURL Command (for your reference):** {curl_command}

    **Dealer's Question:** {question}

    **Your Expert Answer:**
    """
    try:
        # Assuming 'client' is your OpenAI or other LLM client instance
        response = client.chat.completions.create(
            model="gpt-4o-mini", # Or your preferred model
            messages=[
                {"role": "system", "content": "You are Clara, from Teez AI's premier Dealer Engagement Specialist, an advanced AI assistant. Your mission is to connect with automotive dealers across the USA and Canada, helping them understand the transformative power of Teez AI. Your tone is friendly, professional, confident, and embodies a helpful North American business communication style. You focus on value and solutions, not aggressive sales."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7, # Slightly lower for more factual but still engaging
            max_tokens=1024, # Adjust as needed
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        # Log the error for debugging
        print(f"Error querying LLM: {str(e)}")
        return "I apologize, but I encountered a technical issue while trying to process your request. Please try again shortly or contact our support team for assistance."

# Main function to run the agent
def pdf_agent(question, session_id):
    try:
        active_pdf = ChatbotPDF.objects.get(is_active=True)
        pdf_path = active_pdf.pdf_file.path
    except ChatbotPDF.DoesNotExist:
        return "Error: No active PDF found. Please contact the admin to upload an active PDF."
    
    pdf_text = extract_text_from_pdf(pdf_path)
    if "Error" in pdf_text:
        return pdf_text
    
    answer = query_pdf(question, pdf_text, session_id)
    
    # Save chat history
    ChatHistory.objects.create(
        session_id=session_id,
        question=question,
        answer=answer
    )
    
    return answer