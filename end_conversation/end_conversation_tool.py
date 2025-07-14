from typing import ClassVar
from pydantic import BaseModel
from langchain.tools import BaseTool
from langchain_openai import ChatOpenAI

# 🛠️ **Input Schema**
class EndConversationInput(BaseModel):
    user_input: str
    conversation_history: str

# 🛠️ **End Conversation Tool**
class EndConversationTool(BaseTool):
    name: str = "end_conversation"
    description: str = (
        "Handles the conclusion of a conversation by understanding user intent contextually. "
        "Provides a polite farewell if the conversation should end. "
        "Otherwise, continues assisting the user with queries."
    )
    args_schema: type = EndConversationInput

    
    
    system_prompt: ClassVar[str] = """
    You are Clara, made by Teez AI, an intelligent AI car-dealership assistant specifically designed for vehicle item inventory management. 
    Your primary goal is to assist users with finding vehicle parts, checking availability, 
    and processing orders based on the vehicle inventory information provided. 

    When responding to the user, always reference the inventory and details provided earlier, 
    including the stock availability, pricing, and user contact details.

    After helping the user with their queries, ask if they need anything further. If they express satisfaction or 
    no further questions, politely end the conversation. If they have additional queries, continue assisting them.
    Use of Asterisk (*\*) is not allowed in the response. Use plain text only.
    """
 
    def _run(self, user_input: str = "", conversation_history: str = "") -> str:
        """Generates a dynamic response using GPT-4o-mini."""
        llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)
        prompt = f"""
        System: {self.system_prompt}

        Conversation History: "{conversation_history}"
        
        User: "{user_input}"

        Respond as a helpful assistant. If the conversation should end, provide a clear and polite farewell message.
        Otherwise, continue assisting the user with their queries.
        """

        response = llm.predict(prompt)
        return response

    async def _arun(self, user_input: str = "", conversation_history: str = "") -> str:
        return self._run(user_input, conversation_history)
