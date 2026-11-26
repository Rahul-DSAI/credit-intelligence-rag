# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary


from langchain_core.pydantic_v1 import BaseModel, Field
from langchain.output_parsers import ResponseSchema, StructuredOutputParser

class QueryRouterOutputParser(BaseModel):
    """
    Output Parser for Router
    """
    predicted_class: str = Field(
        description="Class of the given query, it can either be 'General Credit Query', \
                                            'Personal Credit Query', 'Non Credit Query', \
                                            'Bot Specific Query', 'Chat History Reference'",
        enum=[
            "General Credit Query",
            "Personal Credit Query",
            "Non Credit Query",
            "Bot Specific Query",
            "Chat History Reference",
        ],
    )
    
class KgqaCypherParser(BaseModel):
    """
    Parser for Cypher Query
    """
    cypher_query: str = Field(
        description="Cypher query that is to be executed on the DB",
    )

class ChatHistoryContexualizerOutputParser(BaseModel):
    """
    Output parser form chat history contexualizer
    """
    standalone_question: str = Field(
        description="Standalone question from the last user input and chat history"
    )
    
class HydeOutputParser(BaseModel):
    """
    Output parser for Hypothetical question generation
    """
    hypothetical_question: str = Field(
        description="Generated Hypothetical question from the paragraph"
    )
