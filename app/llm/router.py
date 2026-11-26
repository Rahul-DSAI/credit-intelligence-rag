# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
from langchain_openai import ChatOpenAI
from .parsers import QueryRouterOutputParser
from langchain_core.prompts import ChatPromptTemplate


class QueryRouter:
    def __init__(
        self,
        llm_ckpt: str,
        system_prompt: str,
        prompt_template: str,
        temperature: float = 0.0,
    ):
        """
        Routes the query in the DAG based on user's intent
        """

        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                ("human", prompt_template),
            ],
        )

        # Chat Model for Query Classification
        self.llm = ChatOpenAI(
            model_name=llm_ckpt,
            temperature=temperature,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            cache=False,
        ).with_structured_output(QueryRouterOutputParser)

        # To get structured output
        self.chain = self.prompt | self.llm

    def getClass(self, query: str) -> str:
        """
        Get the intent of the user based on the query
        """
        # Format the prompt and get AI Response
        ai_response = self.chain.invoke({"user_query": query})
        return ai_response.predicted_class
