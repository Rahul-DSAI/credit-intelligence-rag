"""
This module handles chat-related functionalities, such as retrieving chat history
and processing Credit Assistant queries.

"""
import traceback
from bson import ObjectId
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from llm.router import QueryRouter
from llm.subscription_manager import SystemMessageManager
from models import (
    graphDB,
    graph_params,
    llm_graph,
    db_connection_string,
    db_name,
    prompts,
)
from models.chat_history_manager import ExtendedMongoDBChatMessageHistory
from validation_schema import ChatHistoryRequestSchema, CreditGeniusQuerySchema


def get_chat_history(request: Request, body: ChatHistoryRequestSchema):
    """
    Retrieves the chat history for the given user from MongoDB.

    Args:
        request (Request): The FastAPI request object.
        body : The request body containing userId and optional size/beforeId.

    Returns:
        JSONResponse: A JSON object containing the chat history or an error message.
    """
    user_id = body.userId
    size = 10 if body.size is None else body.size
    try:
        mongo_client = ExtendedMongoDBChatMessageHistory(
            session_id=user_id,
            connection_string=db_connection_string,
            database_name=db_name,
        )

        query = {
            "SessionId": mongo_client.session_id,
            "History.type": {"$ne": "system"},
        }

        if body.beforeId is not None:
            query["_id"] = {"$lt": ObjectId(body.beforeId)}

        chat_history = mongo_client.query_messages(query, size)

        # Preprocess before sending
        out = []
        for chat in chat_history:
            item = chat["data"]["additional_kwargs"]["processed"]
            item["_id"] = str(chat["_id"])
            out.append(item)

        return JSONResponse(
            status_code=200, content={"status": "success", "chat_history": out}
        )
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"status": "failed", "error": str(e)}
        )


def ask_credit_genius(request: Request, body: CreditGeniusQuerySchema):
    """
    Processes a Credit Assistant query for a given user and provides a response.

    Args:
        body: The request body containing user input, userId, is_premium, and is_verified.

    Returns:
        JSONResponse: A JSON object containing the response from the model.
    """
    try:
        # Get params
        user_id = body.userId
        user_query = body.user_input
        is_premium = body.is_premium
        is_verified = body.is_verified

        # Create db client for storing messages
        mongo_client = ExtendedMongoDBChatMessageHistory(
            session_id=user_id,
            connection_string=db_connection_string,
            database_name=db_name,
        )

        num_messages = len(mongo_client.messages)
        # Classify The quary
        query_router = QueryRouter(
            llm_ckpt=graph_params["router_llm"],
            system_prompt=graph_params["router_base_sys_prompt"],
            prompt_template=graph_params["router_prompt_temp"],
        )

        classification = query_router.getClass(query=user_query)
        print(f"Classified intent: {classification}")

        print(num_messages)
        print((num_messages - 1) / 2)

        unregister_response = {
            "response": "Please register yourself to send more messeges.",
            "intent": classification,
            "contexualized_query": None,
            "retrived_context": None,
            "question_number": None,
            "premium_button": False,
            "verified_button": True,
        }
        # Premium User
        if is_premium:
            pass
        # Verified but not premium
        elif is_verified:
            if (num_messages - 1) / 2 < 10:
                pass
            # When user limit is over
            else:
                unregister_response["response"] = (
                    "Please upgrade to premium to send more messeges."
                )
                unregister_response["premium_button"] = True
                unregister_response["verified_button"] = False
                response = unregister_response
                return JSONResponse(status_code=200, content=response)
        # Not verified and premium
        else:
            if (num_messages - 1) / 2 < 10:
                if classification == "Personal Credit Query":
                    unregister_response["response"] = (
                        "Please register yourself to ask premium questions."
                    )
                    response = unregister_response
                    return JSONResponse(status_code=200, content=response)
                else:
                    pass
            else:
                unregister_response["response"] = (
                    "Please register yourself and upgrade to premium to send more messeges."
                )
                unregister_response["premium_button"] = True
                response = unregister_response
                return JSONResponse(status_code=200, content=response)

            # If the classified intent requires updating the graph database
        if classification in ["Chat History Reference", "Personal Credit Query"]:
            status = graphDB.check_and_update_borrower(UserID=user_id)
            if status == 403:
                unregister_response["question_number"] = (num_messages // 2) + 1
                unregister_response["response"] = (
                        "Please register yourself to ask premium questions."
                    )
                return JSONResponse(status_code=200, content=unregister_response)

        # print(prompts)
        # Updates the System Message if needed
        msg_manager = SystemMessageManager(prompts, mongo_client)
        msg_manager.handle_initial_message(is_premium)
        msg_manager.upgrade_user_message(is_premium)

        # Append information in the graph
        graph_params["query"] = user_query
        graph_params["chat_history"] = mongo_client
        graph_params["isUserPremium"] = is_premium
        graph_params["userID"] = user_id

        # Flow through the graph
        out = llm_graph.invoke(graph_params)

        response = {
            "response": out["response"],
            "intent": out["intent"],
            "contexualized_query": out["contexualized_query"],
            "retrived_context": out["retrived_context"],
            "question_number": out["question_number"],
            "premium_button": out["premium_button"],
            "verified_button": out["verified_button"],
        }

        return JSONResponse(status_code=200, content=response)
    except Exception as e:
        print(traceback.format_exc())
        print("ERROR:", str(e))
        
        response = {
            "response": "Something went wrong!",
            "intent": None,
            "contexualized_query": None,
            "retrived_context": None,
            "question_number": None,
            "premium_button": False,
            "verified_button": True if str(e) == "FORBIDDEN" else False,
            "error_message": str(e),
        }
        return JSONResponse(status_code=500, content=response)
