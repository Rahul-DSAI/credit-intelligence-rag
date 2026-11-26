'''
Imports relevant for handling API routes, requests, validation schemas, responses, and controllers.
'''
from fastapi import APIRouter, Request,Query
from typing import Optional
from validation_schema import (
    ChatHistoryRequestSchema,
    CreditGeniusQuerySchema,
    ChatHistoryResponseSchema,
    CreditGeniusResponseSchema,
)
from controller import chat_controller
from starlette.responses import JSONResponse


router = APIRouter(prefix="/chat", tags=["Chat"])

'''
Get the chat history for a user from MongoDB and return it as a JSON response.
'''
@router.get(
    "/getChatHistory",
    summary="Get API for Chat History",
    response_model=ChatHistoryResponseSchema,
)
def get_chat_history(
    request: Request,
    userId: str =Query(..., description="User ID for chat history retrieval"),
    beforeId: Optional[str] = Query(None, description="ID of the last message to paginate before"),
    size: Optional[int] = Query(None, description="Number of messages to retrieve")
):
    """
    Retrieves the chat history for a user from MongoDB.

    Args:
        request (Request): The incoming request.
        userId (str): ID of the user whose chat history is requested.
        beforeId (Optional[str]): ID of the last message to paginate before.
        size (Optional[int]): Number of messages to retrieve.
        current_user (User): The currently authenticated user.
        chat_controller (ChatController): The ChatController instance.

    Returns:
        ChatHistoryResponseSchema: A JSON object containing the chat history or an error message.
    """
    try:
        body = ChatHistoryRequestSchema(
            userId=userId, 
            beforeId=beforeId, 
            size=size 
        )
        return chat_controller.get_chat_history(
            request=request,
            body=body
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"message": str(e)})


@router.post(
    "/askCreditAssistant",
    summary="Ask Credit Assistant API",
    response_model=CreditGeniusResponseSchema,
)
def ask_credit_genius(request: Request, body: CreditGeniusQuerySchema):
    '''
    Endpoint for asking Credit Assistant API.

    Args:
        request: Request object containing the HTTP request data.
        body: CreditGeniusQuerySchema object with user input, userId, 
        is_premium, and is_verified.

    Returns:
        CreditGeniusResponseSchema: JSON response containing the 
        Credit Assistant API response.
    '''
    try:
        return chat_controller.ask_credit_genius(request, body)
    except Exception as e:
        return JSONResponse(status_code=500, content={"message": str(e)})
