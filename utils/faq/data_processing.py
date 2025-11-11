import os
import tempfile
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import (
    CSVLoader,
    PyMuPDFLoader,
    Docx2txtLoader,
    TextLoader,
)
from langchain.text_splitter import RecursiveCharacterTextSplitter
from django.conf import settings
from langchain_core.documents import Document
import requests


# Base path for FAISS storage
BASE_FAISS_PATH = "faiss_vectorstore"

# Initialize embeddings
OPENAI_API_KEY = settings.OPENAI_API_KEY
embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)


def get_or_create_faiss_index(dealer_folder_name=None):
    """
    Create or return the FAISS vector store index inside a specified sub-directory.

    Args:
        dealer_folder_name (str): The name of the sub-directory inside `faiss_vectorstore/`.

    Returns:
        FAISS index object
    """

    # Define FAISS directory for the dealer
    if dealer_folder_name:
        faiss_path = os.path.join(BASE_FAISS_PATH, dealer_folder_name)

    else:
        faiss_path = BASE_FAISS_PATH

    # Ensure the directory exists
    os.makedirs(faiss_path, exist_ok=True)

    faiss_index_path = os.path.join(faiss_path, "index.faiss")

    # Load or create FAISS index
    if os.path.exists(faiss_index_path):
        print(f"✅ FAISS index found in {faiss_path}. Loading it...")
        db = FAISS.load_local(
            faiss_path, embeddings, allow_dangerous_deserialization=True
        )
    else:
        print(f"🆕 Creating a new FAISS index in {faiss_path}...")
        # Create a dummy document to initialize the index
        from langchain_core.documents import Document

        dummy_text = "This is a temporary document used to initialize the FAISS index."
        dummy_docs = [Document(page_content=dummy_text)]

        # Create the index with a single document
        db = FAISS.from_documents(dummy_docs, embeddings)

        # Save to the specified path
        db.save_local(faiss_path)

        # Now we load it back to ensure everything is initialized properly
        db = FAISS.load_local(
            faiss_path, embeddings, allow_dangerous_deserialization=True
        )

    return db, faiss_path


def chunk_and_embedded_data_to_faiss_index(documents, dealer_folder_name):
    """
    Chunks data and stores it in the FAISS vector store.
    """
    # Chunk data
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30)
    chunked_docs = text_splitter.split_documents(documents)

    # ✅ Load or create FAISS index for the dealer
    db, faiss_path = get_or_create_faiss_index(dealer_folder_name)

    # Add chunked data to the vector store
    db.add_documents(chunked_docs)

    # Save locally
    db.save_local(faiss_path)

    print("✅ Vector store updated with new chunks!")

# local working
# def store_data_to_vector_store(file_path, dealer_folder_name=None):
#     """Loads file data, processes it into chunks, and store it in the FAISS vector store."""
#     # CSV
#     ext = os.path.splitext(file_path)[1].lower()
#     print(ext)

#     if ext == ".csv":
#         print("📄 Loading CSV file...")
#         loader = CSVLoader(file_path=file_path)
#     elif ext == ".pdf":
#         print("📄 Loading PDF file...")
#         loader = PyMuPDFLoader(file_path)
#     elif ext == ".docx":
#         print("📄 Loading DOCX file...")
#         loader = Docx2txtLoader(file_path)
#     elif ext == ".txt":
#         print("📄 Loading TXT file...")
#         loader = TextLoader(file_path)
#     else:
#         raise ValueError("❌ Unsupported file format! Supported: CSV, PDF, DOCX, TXT.")

#     documents = loader.load()

#     if not documents:
#         return

#     chunk_and_embedded_data_to_faiss_index(
#         documents, dealer_folder_name=dealer_folder_name
#     )

#     print("Data embedded and appened to the vector store!")
def store_data_to_vector_store(file_path, dealer_folder_name=None):
    """Loads file data, processes it into chunks, and stores it in the FAISS vector store."""
    # Check if file_path is a URL (e.g., S3 URL)
    is_url = file_path.startswith(("http://", "https://"))

    if is_url:
        # Create a temporary file with the same extension as the URL
        ext = os.path.splitext(file_path)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as temp_file:
            temp_file_path = temp_file.name

            # Download the file from the URL
            try:
                print(f"🌐 Downloading file from {file_path}...")
                response = requests.get(file_path)
                response.raise_for_status()  # Raise an error for bad status codes
                temp_file.write(response.content)  # Write content to temp file
            except requests.RequestException as e:
                raise RuntimeError(f"❌ Error downloading file from {file_path}: {str(e)}")
    else:
        # If file_path is a local path, use it directly
        temp_file_path = file_path
        ext = os.path.splitext(file_path)[1].lower()

    print(f"📂 File extension: {ext}")

    try:
        # Choose the appropriate loader based on file extension
        if ext == ".csv":
            print("📄 Loading CSV file...")
            loader = CSVLoader(file_path=temp_file_path)
        elif ext == ".pdf":
            print("📄 Loading PDF file...")
            loader = PyMuPDFLoader(file_path=temp_file_path)
        elif ext == ".docx":
            print("📄 Loading DOCX file...")
            loader = Docx2txtLoader(file_path=temp_file_path)
        elif ext == ".txt":
            print("📄 Loading TXT file...")
            loader = TextLoader(file_path=temp_file_path)
        else:
            raise ValueError("❌ Unsupported file format! Supported: CSV, PDF, DOCX, TXT.")

        # Load the documents
        documents = loader.load()

        if not documents:
            print("⚠️ No documents loaded from the file.")
            return

        # Process and store in FAISS vector store
        chunk_and_embedded_data_to_faiss_index(
            documents, dealer_folder_name=dealer_folder_name
        )

        print("✅ Data embedded and appended to the vector store!")

    finally:
        # Clean up the temporary file if it was created (only for URLs)
        if is_url and os.path.exists(temp_file_path):
            print(f"🧹 Cleaning up temporary file: {temp_file_path}")
            os.remove(temp_file_path)

# def reset_faiss_vector_store():
#     # ✅ Load or create FAISS index
#     db = get_or_create_faiss_index()

#     # Reset the vector store
#     db = FAISS.from_documents([], embeddings)
#     db.save_local(faiss_path)
