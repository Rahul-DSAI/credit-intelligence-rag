# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from .parsers import ChatHistoryContexualizerOutputParser


class ChatHistoryContexualizer:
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
            model_name=llm_ckpt,
            temperature=temperature,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            cache=False,
        ).with_structured_output(ChatHistoryContexualizerOutputParser)

        # LLM chain
        self.chain = self.prompt | self.llm

    def contexualize(self, user_last_message, chat_history):
        out = self.chain.invoke(
            {"chat_history": chat_history, "last_sent": user_last_message}
        )
        return out.standalone_question
