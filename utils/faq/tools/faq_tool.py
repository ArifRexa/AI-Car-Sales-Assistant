from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.tools import StructuredTool
import os
from pydantic import BaseModel, Field
from langchain_community.tools import BaseTool
from typing import Optional, Type


BASE_FAISS_PATH = "faiss_vectorstore"
embeddings = OpenAIEmbeddings(api_key=os.getenv("OPENAI_API_KEY"))


class FAQToolInput(BaseModel):
    query: str = Field(description="Search query for retrieving relevant documents.")
    # dealer_folder_name: Optional[str] = Field(
    #     None, description="Optional dealer-specific folder name for FAISS storage."
    # )


# Define tool class
class FAQTool(BaseTool):
    name: str = "FAQ_tool"
    description: str = "Retrieves relevant information from FAISS vector database and answer to user questions based on the content of the FAISS vector database."
    args_schema: Type[BaseModel] = FAQToolInput
    dealer_id: Optional[str] = None
    
    
    def __init__(self,dealer_id, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dealer_id = dealer_id
    

    def _run(self, query: str):
        dealer_folder_name = f"dealer_{self.dealer_id}"
        print(dealer_folder_name)
        faiss_path = (
            os.path.join(BASE_FAISS_PATH, dealer_folder_name)
            if dealer_folder_name
            else BASE_FAISS_PATH
        )
        if not os.path.exists(faiss_path):
            return "no answer found"

        knowledge_base = FAISS.load_local(
            faiss_path, embeddings, allow_dangerous_deserialization=True
        )
        similar_docs = knowledge_base.similarity_search(query, k=3)

        return "\n\n".join(doc.page_content for doc in similar_docs)
