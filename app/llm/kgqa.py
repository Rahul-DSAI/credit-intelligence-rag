# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
from .parsers import KgqaCypherParser
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

class KGQA:
    def __init__(
        self,
        llm_ckpt: str,
        system_prompt: str,
        prompt_template: str,
        temperature: float = 0.0,
    ):
        # Chat message Prompt
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                ("human", prompt_template),
            ]
        )

        # Chat Model for Query Classification
        self.llm = ChatOpenAI(
            model_name=llm_ckpt, temperature=temperature, openai_api_key=os.getenv('OPENAI_API_KEY'),
            cache = False
        ).with_structured_output(KgqaCypherParser)

        # LLM chain
        self.chain = (
            self.prompt | self.llm 
        )

    def generateQuery(self, query: str, user_id: str) -> str:
        out =  self.chain.invoke(
            {
                'query' : query,
                'userID' : user_id
            }
        )
        return out.cypher_query