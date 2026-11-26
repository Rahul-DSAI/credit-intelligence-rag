# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary
"""
Data structure representing the state of a 
Directed Acyclic Graph (DAG) for the Credit Assistant system.
Includes various attributes such as user ID, different LLMs, 
system prompts, prompt templates, chat history, query details, 
context retrieval, prompt conditions, response, and button statuses.
"""
import os
import logging
import traceback
from typing import TypedDict, Type

from dotenv import load_dotenv

from langgraph.graph import END, StateGraph
from langchain_openai import ChatOpenAI
from langchain_core.prompts import HumanMessagePromptTemplate

from models.chat_history_manager import ExtendedMongoDBChatMessageHistory
from .utils import get_american_date_time
from .kgqa import KGQA
from .router import QueryRouter
from .chat_contexualizer import ChatHistoryContexualizer
from .retriver import SentenceWindowRetrival, Neo4jConnection

# Load .env
assert load_dotenv(), ".env file not found."
logger = logging.getLogger(__name__)


TheCreditGenius = ChatOpenAI(
    model_name="gpt-4-turbo",
    temperature=0.0,
    openai_api_key=os.getenv("OPENAI_API_KEY"),
)

graph = Neo4jConnection(
    uri=os.getenv("NEO4J_URI"),
    user=os.getenv("NEO4J_USERNAME"),
    pwd=os.getenv("NEO4J_PASSWORD"),
)


class GraphState(TypedDict):
    """
    Data structure used to represent state of the DAG
    """

    # Direct Inputs | Not changed in any nodes
    userID: str

    # [LLMs]
    contexualizer_llm: str
    credit_genius_llm: str
    router_llm: str
    kg_llm: str

    # # System_prompts
    contexualizer_sys_prompt: str
    router_base_sys_prompt: str
    router_premium_sys_prompt: str
    kg_llm_sys_prompt: str

    # Prompt templates
    kg_llm_prompt_template: str
    router_prompt_temp: str
    contexualizer_prompt_temp: str
    credit_genius_with_context_prompt: Type[HumanMessagePromptTemplate]
    credit_genius_without_context_prompt: Type[HumanMessagePromptTemplate]

    # # Credit Assistant Memory and LLM
    chat_history: Type[ExtendedMongoDBChatMessageHistory]

    # Updated in nodes
    # Input, Intent and Contexualized Input
    query: str
    intent: str
    contexualized_query: str = None
    generated_cypher: str = None

    # VectorDB and retrival
    retrived_context: str = None
    swr: Type[SentenceWindowRetrival]

    # Prompt condtions
    isContextAvailable: bool
    isContexualized: bool = False
    isUserPremium: bool

    # response [Either updated by Agent or Credit Assistant]
    response: str

    # Question number
    question_number: int
    premium_button: bool = False
    verified_button: bool = False


def router_node(state):
    """
    Function to handle routing logic based on user premium status and contextualization of queries.

    Args:
        state (dict): Dictionary containing the current state information.

    Returns:
        dict: Dictionary with the intent of the routed query.

    Raises:
        Exception: If an error occurs during the routing process.
    """
    try:
        if state["isUserPremium"]:
            cell = QueryRouter(
                llm_ckpt=state["router_llm"],
                system_prompt=state["router_premium_sys_prompt"],
                prompt_template=state["router_prompt_temp"],
            )
        else:
            cell = QueryRouter(
                llm_ckpt=state["router_llm"],
                system_prompt=state["router_base_sys_prompt"],
                prompt_template=state["router_prompt_temp"],
            )

        # If query is contexualized then
        if state["isContexualized"]:
            input_query = state["contexualized_query"]
        else:
            input_query = state["query"]

        out = cell.getClass(input_query)
        return {"intent": out}
    except Exception as error:
        logger.error("Node: router_node -  Traceback: %s", str(traceback.format_exc()))
        raise error


# def denyResponse(state):
#     try:
#         state['premium_button'] = True
#         return {
#             "response": "Please upgrade your account to ask Premium Questions.",
#             "intent": state["intent"],
#             "contexualized_query": state["contexualized_query"],
#             "retrived_context": state["retrived_context"],
#             "generated_cypher": state["generated_cypher"],
#             "question_number" : 'not_applicable',
#             "premium_button" : state['premium_buttonn'],
#             "verified_button" : state['verified_buttonn'],
#         }
#     except Exception as error:
#         logger.error('Node: denyResponse', error)
#         raise error


def decide_flow_based_on_intent(state):
    """
    Decides the flow based on the intent extracted from the state dictionary.

    Parameters:
    - state (dict): The state dictionary containing the extracted intent.

    Returns:
    - str: The action to be triggered based on the intent.

    Raises:
    - Exception: If an error occurs during the flow decision process.
    """
    try:
        intent = state["intent"]

        # If General then trigger vectorDB
        if intent == "General Credit Query":
            return "triggerVectorDB"

        # If Personal Credit Query update the graph state
        elif intent == "Personal Credit Query":
            # if not state["isUserPremium"]:
            #     return "triggerDenialResponse"
            return "triggerKGRetriver"

        # Direct Credit Assistant Path
        elif intent in [
            "Non Credit Query",
            "Bot Specific Query",
        ]:
            return "triggerCreditGenius"

        # Contexualizer for Chat History ->  Get a standalone question for chat history
        elif intent == "Chat History Reference":
            return "triggerContexualizer"
        return "unknownIntent"
    except Exception as error:
        logger.error(
            "Node: decide_flow_based_on_intent -  Traceback: %s", str(traceback.format_exc()))
        raise error


def contexualizer_node(state):
    """
    Execute the contexualizer node to process chat history references.

    Args:
        state (dict): The current state containing necessary information.

    Returns:
        dict: Dictionary with the contexualized query and a indicating contexualization.

    Raises:
        Exception: If an error occurs during the contexualization process.
    """
    try:
        # Contexualizer is only triggered if Intent is chat history reference
        # Append the User query

        cell = ChatHistoryContexualizer(
            llm_ckpt=state["contexualizer_llm"],
            system_prompt=state["contexualizer_sys_prompt"],
            prompt_template=state["contexualizer_prompt_temp"],
        )

        # Generate chat history
        chat_history = ""
        for index, message in enumerate(state["chat_history"].messages[1:]):
            if index % 2 == 0:
                chat_history += (
                    f"USER: {message.additional_kwargs['processed']['text']}\n"
                )
            else:
                chat_history += (
                    f"ASSISTANT: {message.additional_kwargs['processed']['text']}\n"
                )

        # Add the latest query
        chat_history += f'USER: {state["query"]}'

        out = cell.contexualize(state["query"], chat_history)

        return {"contexualized_query": out, "isContexualized": True}
    except Exception as error:
        logger.error("Node: contexualizer_node -  Traceback: %s", str(traceback.format_exc()))
        raise error


def credit_genius_node(state):
    """
    Execute the Credit Assistant node to interact with the
    AI model and update the chat history with prompts and responses.
    Handles context availability and adds timestamps to messages.
    Returns a dictionary with response details.
    """
    try:
        time_json = get_american_date_time()

        # Check if Context is available
        is_context_available = state["isContextAvailable"]

        # If context is available choose 'credit_genius_with_context_prompt'
        if is_context_available:
            human_prompt = state["credit_genius_with_context_prompt"].format(
                query=state["query"],
                context=state["retrived_context"],
                query_class=state["intent"],
            )

        # Else choose without context Human prompt template
        else:
            human_prompt = state["credit_genius_without_context_prompt"].format(
                query=state["query"], query_class=state["intent"]
            )

        chat_length = len(state["chat_history"].messages)
        q_num = (chat_length // 2) + 1

        # Add additional information
        human_prompt.additional_kwargs = {
            "processed": {
                "time": time_json["time"],
                "date": time_json["date"],
                "text": state["query"],
                "sent_by_user": True,
                "question_number": q_num,
            }
        }

        # Add human prompt to chat history
        state["chat_history"].add_message(human_prompt)

        # LLM call to get AI response
        ai_response = TheCreditGenius.invoke(state["chat_history"].messages)

        time_json = get_american_date_time()
        ai_response.additional_kwargs = {
            "processed": {
                "time": time_json["time"],
                "date": time_json["date"],
                "text": ai_response.content,
                "sent_by_user": False,
                "question_number": q_num,
            }
        }

        # Add the AI Message back
        state["chat_history"].add_message(ai_response)

        return {
            "response": ai_response.content,
            "intent": state["intent"],
            "contexualized_query": state["contexualized_query"],
            "retrived_context": state["retrived_context"],
            "generated_cypher": state["generated_cypher"],
            "question_number": q_num,
            "premium_button": False,
            "verified_button": False,
        }
    except Exception as error:
        logger.error("Node: credit_genius_node -  Traceback: %s", str(traceback.format_exc()))
        raise error


def retrive_from_vector_db(state):
    """
    Retrieve relevant contextual information from
    the vector database based on the provided state.
    :param state: Dictionary containing necessary
    information for retrieval
    :return: Dictionary indicating the availability
    of context and the retrieved context if available
    """
    try:
        # Get the database
        print("\n topK:: ",state["swr"].topK,"\n")
        print("\n query:: ",state["query"])
        print("\n isContexualized:: ",state["isContexualized"])
        vector_db = state["swr"].vectorDB

        # Get contexualization information
        is_contexualized = state["isContexualized"]

        # If query is contexualized then retrive using the standalone question
        if is_contexualized:
            # Get topK similar
            retrived_questions = vector_db.similarity_search_with_score(
                state["contexualized_query"], k=state["swr"].topK
            )
        else:
            # If not then query the db directly
            retrived_questions = vector_db.similarity_search_with_score(
                state["query"], k=state["swr"].topK
            )

        # Filtering using Similarity score
        relevant_questions = list(
            filter(lambda x: x[-1] < state["swr"].maxSimilarity, retrived_questions)
        )
        print("\n relevant_questions:: ",relevant_questions,"\n")
        if not relevant_questions:
            return {"isContextAvailable": False}

        relevent_contexts = list(
            map(lambda x: state["swr"].mapper[x[0].page_content], relevant_questions)
        )

        return {
            "isContextAvailable": True,
            "retrived_context": " ".join(relevent_contexts),
        }
    except Exception as error:
        logger.error("Node: retrive_from_vector_db -  Traceback: %s", str(traceback.format_exc()))
        raise error


def retrive_from_kg(state):
    """
    Retrieve information from the Knowledge Graph using the KGQA module.
    :param state: Dictionary containing the current state information.
    :return: Dictionary with context retrieval status and retrieved context.
    """
    try:
        # Generate the cypher query
        cypher_kg_writer = KGQA(
            llm_ckpt=state["kg_llm"],
            system_prompt=state["kg_llm_sys_prompt"],
            prompt_template=state["kg_llm_prompt_template"],
            temperature=0.0,
        )

        if state["isContexualized"]:
            input_query = state["contexualized_query"]
        else:
            input_query = state["query"]

        # Generate the cypher query
        cypher_query = cypher_kg_writer.generateQuery(
            query=input_query, user_id=state["userID"]
        )
        state["generated_cypher"] = cypher_query

        # Retrive context
        try:
            kg_context = graph.query(cypher_query)
        except:
            kg_context = ""

        return {
            "isContextAvailable": True if kg_context else False,
            "retrived_context": kg_context,
        }
    except Exception as error:
        logger.error("Node: retrive_from_kg - Traceback: %s", traceback.format_exc())
        raise error


def built_graph():
    """
    Builds a state graph for the workflow with specific nodes
    and conditional edges based on intent.
    The graph starts at the router node and progresses
    through different nodes like contexualizer, Credit Assistant,
    vector database, and KG based on the intent.
    Handles exceptions and logs errors appropriately.
    """
    try:
        # Start graph with state schema
        workflow = StateGraph(schema=GraphState)

        # Add nodes
        workflow.add_node("router", router_node)
        workflow.add_node("contexualizer", contexualizer_node)
        workflow.add_node("credit_genius", credit_genius_node)
        workflow.add_node("vector_database", retrive_from_vector_db)
        workflow.add_node("kg", retrive_from_kg)
        # workflow.add_node("deny_to_response", denyResponse)

        # Router is the Entry point to the graph
        workflow.set_entry_point("router")

        # Based on Intent choose Next Node
        workflow.add_conditional_edges(
            "router",
            decide_flow_based_on_intent,
            {
                # If General then Retrive from VectorDB
                "triggerVectorDB": "vector_database",
                # If Non Credit or Bot specific Trigger Credit Assistant
                "triggerCreditGenius": "credit_genius",
                # If Chat History Reference trigger Contexualizer
                "triggerContexualizer": "contexualizer",
                # If Personal trigger Credit Agent
                "triggerKGRetriver": "kg",
                # Denial Resonse
                # "triggerDenialResponse": "deny_to_response",
            },
        )

        # Once the query if a Standalone query, perform Intent classification
        # Send it back to the Router
        workflow.add_edge("contexualizer", "router")
        workflow.add_edge("kg", "credit_genius")

        # # Connect Vector DB to Credit Assistant
        workflow.add_edge("vector_database", "credit_genius")

        # # Add ENTRY and END at Credit Assistant node
        workflow.add_edge("credit_genius", END)
        # workflow.add_edge("deny_to_response", END)

        # Compile the graph
        g = workflow.compile()

        return g
    except Exception as error:
        logger.error("Main function for building graph - Traceback: %s", traceback.format_exc())
        raise error
