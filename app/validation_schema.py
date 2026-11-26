from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Union

# ===========================
# Request Schemas
# ===========================

class CreditGeniusQuerySchema(BaseModel):
    user_input: str = Field(..., description="This is user's query", min_length=1)
    userId: str
    is_premium: bool
    is_verified: bool

class ChatHistoryRequestSchema(BaseModel):
    userId: str
    beforeId: Optional[str] = Field(None, description="ID of the message before which to retrieve chat history")
    size: Optional[int] = Field(None, description="Number of messages to retrieve")

# ===========================
#   Response Schemas
# ===========================

class CreditGeniusResponseSchema(BaseModel):
    contexualized_query : Optional[str] = Field(None) 
    intent : str 
    response : str 
    retrived_context : Optional[str] = Field(None) 
    premium_button : bool
    question_number : Optional[Union[str, int]]
    error_message: Optional[str] = Field(None)
    verified_button: bool 

class ChatItem(BaseModel):
    _id: str
    time: str
    date: str
    text: str
    sent_by_user: bool


class ChatHistoryResponseSchema(BaseModel):
    chat_history : List[ChatItem]
    status : str

