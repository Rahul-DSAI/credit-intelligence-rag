# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os, re
from .utils import *
from tqdm import tqdm
from neo4j import GraphDatabase
from langchain_openai import OpenAIEmbeddings
from .hyde import HypotheticalQuestionGenerator
from langchain_community.vectorstores import Chroma


class SentenceWindowRetrival:
    """
    Generated Hypothetical questions on overlapping context
    along with sentence window retrival
    """

    def __init__(self, 
                config : dict,
                prompts: dict):
        # Load all text from PDFs
        self.topK = config["rag"]["topK"]
        self.block_size = config["rag"]["block_size"]
        self.window_size = config["rag"]["window_size"]
        self.maxSimilarity = config["rag"]["maxSimilarity"]
        self.persist_dir = config["rag"]["persist_dir"]
        self.corpus = load_pdfs_from_folder(config["pdfs_path"])

        # Init LLMs
        self.embedding_model = OpenAIEmbeddings(model=config["rag"]["embedding_model"])
        self.hyde = HypotheticalQuestionGenerator(
            prompt=prompts["hyde"]["instruction"],
            llm_ckpt=config["hyde"]["instruction_llm"],
            max_tokens=config["hyde"]["max_tokens"],
            temperature=config["hyde"]["temperature"],
            batch_size=config["hyde"]["batch_size"],
        )

    def split_into_sentences(self) -> None:
        """
        Splits the text corpus into chunks of sentences
        """
        sentences = re.split(r"(?<=[.?!])\s+", self.corpus)
        self.cache = [{"index": i, "sentence": x} for i, x in enumerate(sentences)]

    def generateChunks(self) -> None:
        """
        Generate overlapping chunks by block size from text corpus
        """

        # Split into sentences
        self.split_into_sentences()

        # Combining sentences in place

        num_sentences = len(self.cache)
        for i in tqdm(range(num_sentences), desc="Combining sentences"):
            combined_sentences = ""

            # Go back by block size
            for j in range(i - self.block_size, i + 1):
                if j >= 0:
                    combined_sentences += self.cache[j]["sentence"] + " "

            # Go forward by block size
            for j in range(i + 1, i + self.block_size + 1):
                # If at last sentence then skip
                if j < num_sentences:
                    combined_sentences += self.cache[j]["sentence"] + " "

            self.cache[i]["combined_sentence"] = combined_sentences.strip()

    def buildMapperQuestionToContext(self) -> None:
        """
        Get a mapper based on Hypothetical questions mapping to their context
        """
        self.computeWindowRetrivals()

        self.mapper = {
            cache["hypothetical_question"]: cache["sentence_window_context"]
            for cache in self.cache
        }

    def generateHypotheticalQuestions(self) -> None:
        # Generate the block size chunks
        self.generateChunks()

        # Generating hypothetical questions
        combined_sentences = list(map(lambda x: x["combined_sentence"], self.cache))
        questions = self.hyde.gen(combined_sentences)

        # Storing
        for cch, q in zip(self.cache, questions):
            cch["hypothetical_question"] = q

        # Cache the mapping for faster retrival
        self.buildMapperQuestionToContext()

    def getHypotheticalQuestions(self) -> list:
        return list(self.mapper.keys())

    def computeWindowRetrivals(self) -> None:
        """
        Computes windows beforehand for faster retrival at runtime
        """

        # Generating chunks

        # Build context top and bottom extended by Window Size
        cache_len = len(self.cache)
        for i in tqdm(range(cache_len), desc="Computing Sentence Window Retrivals"):

            window_context = ""
            # Go back by Window Size, contexts are overlapping so extend by 'sentence' key
            for j in range(i - self.window_size, i + 1):
                if j >= 0:
                    window_context += self.cache[j]["sentence"] + " "

            # Go forward by Window Size, contexts are overlapping so extend by 'sentence' key
            for j in range(i + 1, i + self.window_size + 1):
                if j < cache_len:
                    window_context += self.cache[j]["sentence"] + " "

            self.cache[i]["sentence_window_context"] = window_context.strip()

    def initVectorDataBase(self) -> None:
        # Get Hypothetical Questions
        hypothetical_questions = self.getHypotheticalQuestions()

        # Restore or build Vector DB
        if not os.path.exists(self.persist_dir):
            self.vectorDB = Chroma.from_texts(
                embedding=self.embedding_model,
                persist_directory=self.persist_dir,
                texts=hypothetical_questions,
            )
        else:
            self.vectorDB = Chroma(
                persist_directory=self.persist_dir,
                embedding_function=self.embedding_model,
            )
            
            
class Neo4jConnection:
    def __init__(self, uri, user, pwd):
        self.__uri = uri
        self.__user = user
        self.__pwd = pwd
        self.__driver = None
        try:
            self.__driver = GraphDatabase.driver(self.__uri, auth=(self.__user, self.__pwd))
        except Exception as e:
            print("Failed to create the driver:", e)
        
    def close(self):
        if self.__driver is not None:
            self.__driver.close()
        
    def query(self, query, parameters=None, db=None):
        assert self.__driver is not None, "Driver not initialized!"
        session = self.__driver.session(database=db) if db is not None else self.__driver.session() 
        response = session.run(query, parameters)
        return str(response.data())
