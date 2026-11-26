# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
import json
from datetime import datetime
from neo4j import GraphDatabase
from .utils import getCreditReport


class Neo4jBorrowerUpdater:
    def __init__(self, uri, cypher_file, database = "neo4j", user = None, password = None):
        if user is not None and password is not None:
            self._driver = GraphDatabase.driver(uri, auth=(user, password))
        else:
            self._driver = GraphDatabase.driver(uri)
        self.database = database

        with open(cypher_file, "r") as file:
            self.query_text = file.read()

    def close(self):
        self._driver.close()

    def check_and_update_borrower(self, UserID):
        try:
            currentDate = datetime.today().strftime("%Y-%m-%d")
            with self._driver.session() as session:
                result = session.run(
                    "MATCH (b:BORROWER {UserID: $UserID}) " "RETURN b, b.Date",
                    UserID=UserID,
                )
                records = list(result)
                if records:
                    properties = records[0]["b"]
                    UserID, date = properties["UserID"], properties["date"]
                    if date == currentDate:
                        return
                    else:
                        # Call Array API To get the JSON
                        creditReport, status = getCreditReport(
                            user_id=str(UserID),
                            app_key=os.getenv("APP_KEY"),
                            server_token=os.getenv("SERVER_TOKEN"),
                        )
                        if status == 200:
                            # Append more information inside the JSON
                            creditReport["CREDIT_RESPONSE"]["BORROWER"]["UserID"] = UserID
                            creditReport["CREDIT_RESPONSE"]["BORROWER"][
                                "CreditInformationDate"
                            ] = currentDate
                            creditReport = {"data": creditReport}
                            # Delete the current node and its relationships
                            session.run(
                                "MATCH (b:BORROWER {UserID: $UserID}) " "DETACH DELETE b",
                                UserID=UserID,
                            )
                            # Repopulate using the provided Cypher query and data dictionary
                            session.run(self.query_text, **creditReport)
                        return status
                else:
                    creditReport, status = getCreditReport(
                        user_id=str(UserID),
                        app_key=os.getenv("APP_KEY"),
                        server_token=os.getenv("SERVER_TOKEN"),
                    )
                    if status == 200:
                        # Append more information inside the JSON
                        currentDate = datetime.today().strftime("%Y-%m-%d")
                        creditReport["CREDIT_RESPONSE"]["BORROWER"]["UserID"] = UserID
                        creditReport["CREDIT_RESPONSE"]["BORROWER"][
                            "CreditInformationDate"
                        ] = currentDate
                        creditReport = {"data": creditReport}
                        # Populate as it does not exist
                        session.run(self.query_text, **creditReport)
                    return status
        
        except Exception as error:
            print('Neo4jBorrowerUpdater :: Is the Server IP whitelisted? : Error :: ', error)
            raise error