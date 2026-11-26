# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
from tqdm import tqdm
from langchain_openai import OpenAI
from langchain_core.prompts import PromptTemplate


class HypotheticalQuestionGenerator:
    def __init__(
        self,
        prompt: str,
        llm_ckpt: str,
        max_tokens: int = 1024,
        batch_size: int = 20,
        temperature: float = 0.0,
    ):
        self.batch_size = batch_size

        # Define the instruction model
        self.instruction_model = OpenAI(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            model_name=llm_ckpt,
            temperature=temperature,
        )

        # Define prompt template
        self.prompt = PromptTemplate.from_template(template=prompt)

    def gen(self, paragraphs: list) -> str:
        prompts = [self.prompt.format(paragraph=para) for para in paragraphs]

        out = []

        # Batch -> Generate -> Process
        for i in tqdm(
            range(0, len(prompts), self.batch_size),
            desc="Generating hypothetical questions",
        ):
            # Build batch
            batch = prompts[i : i + self.batch_size]
            # Generate hypothetical questions per batch
            questions = self.instruction_model.generate(batch).generations

            # Preprocess questions
            for j, q in enumerate(questions):
                generatedQuestion = q[0].text.replace("\n", "").replace('"', "").strip()
                out.append(generatedQuestion)

        return out
