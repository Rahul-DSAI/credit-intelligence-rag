# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

from typing import Type 
from langchain_core.messages.system import SystemMessage
from models.chat_history_manager import ExtendedMongoDBChatMessageHistory

class SystemMessageManager:
    def __init__(self, prompts, db_client : Type[ExtendedMongoDBChatMessageHistory]):
        self.prompts = prompts
        self.db_client = db_client
        # print(prompts)

    def handle_initial_message(self, is_premium : bool) -> None:
        if len(self.db_client.messages) < 1:
            content_key = "premium_system_message" if is_premium else "base_system_message"
            message = SystemMessage(content=self.prompts["the_credit_genius"][content_key])
            message.additional_kwargs = {"premium_system_message": is_premium}
            self.db_client.add_message(message)

    def upgrade_user_message(self, is_premium: bool) -> None:
        initial_message = self.db_client.get_first_message()
        if is_premium != initial_message.additional_kwargs["premium_system_message"]:
            content_key = "premium_system_message" if is_premium else "base_system_message"
            new_message = SystemMessage(content=self.prompts["the_credit_genius"][content_key])
            new_message.additional_kwargs = {"premium_system_message": is_premium}
            self.db_client.modify_first_message(new_message)

