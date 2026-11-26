# @Author: Hrithick Sen
# @Date: 26 July, 2024
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
import pytz
import yaml
import fitz
import requests
from datetime import datetime
import time

project_env = os.getenv("PROJECT_ENVIRONMENT")
array_url = os.getenv("ARRAY_URL") if project_env == "development" else os.getenv("ARRAY_PROD_URL")


def preprocess(text):
    text = text.replace("\n", " ").replace("\r", "")
    return text


def PyMuPDFLoader(pdf_path, skip_first=False):
    """
    Extract text from PDF by sorting vertically.
    Assumes the text in PDF is single column.
    Visit:  https://stackoverflow.com/a/62325843
    """

    text = ""
    doc = fitz.open(pdf_path)
    for page in doc:

        # Skip first if needed
        if skip_first and page.number == 0:
            continue

        # Extract text from PDFs by blocks and then sort them
        blocks = page.get_text("blocks")
        blocks.sort(key=lambda block: block[1])

        for content in blocks:
            blockText = content[4]
            blockText = preprocess(blockText)
            text += blockText

    return text.strip()


def load_pdfs_from_folder(folder_path):
    """
    Load PDF from a directory.
    """
    extracted_text = ""
    for file in os.listdir(folder_path):
        full_path = os.path.join(folder_path, file)
        pdfText = PyMuPDFLoader(full_path)
        extracted_text += pdfText
    return extracted_text


def load_config(file_path):
    """
    Load data from a YAML file.
    """
    with open(file_path, "r") as file:
        data = yaml.safe_load(file)
    return data


def get_american_date_time():
    """
    Get Easter time
    """
    eastern = pytz.timezone("US/Eastern")
    current_datetime = datetime.now(eastern)

    american_date = current_datetime.strftime("%Y-%m-%d")
    american_time = current_datetime.strftime("%I:%M %p")

    date_time_json = {"date": american_date, "time": american_time}

    return date_time_json


# For fetching credit responses
def regenrate_token(user_id, app_key, server_token):
    resp = None
    status = None
    try:
        url = f"{array_url}/authenticate/v2/usertoken"

        payload = {"ttlInMinutes": "60", "userId": user_id, "appKey": app_key}

        headers = {
            "accept": "application/json",
            "x-array-server-token": server_token,
            "content-type": "application/json",
        }
        print("regenrate_token:: url-",url,"-")
        response = requests.post(url, json=payload, headers=headers)
        print(response.status_code)
        # print(response.json())
        if response.status_code in [200]:
            resp = response.json()
            status = 200
        else:
            status = response.status_code
    except Exception as error:
        print(error)
    finally:
        return resp, status


def order_credit_report(user_id, server_token, user_token):
    resp = None
    try:
        url = f"{array_url}/report/v2"
        product_code = "exp1bReportScore"

        payload = {
            "productCode": product_code,
            "userId": user_id
        }

        headers = {
            "accept": "application/json",
            "x-array-server-token": server_token,
            "x-array-user-token": user_token,
            "content-type": "application/json"
        }

        response = requests.post(url, json=payload, headers=headers)
        if response.status_code in [200]:
            resp = response.json()
            
    except Exception as error:
        print(error)
    finally:
        return resp


# THIRD STEP
def retrieve_credit_report(report_key, display_token):
    resp = None
    try:
        """
        Retrive credit report from Array given report_key and display_token
        """
        url = f"{array_url}/report/v2?reportKey={report_key}&displayToken={display_token}&live=false"
        headers = {"content-type": "application/json"}
        
        received_status = False
        retry_count = 0
        max_retries = 5 
        delay = 3  # Initial delay for retry logic (in seconds)
        report = None
        while (not received_status) and retry_count < max_retries:
            response = requests.get(
                url,
                headers= headers
            )
            if response.status_code == 200:
                received_status = True
                report = response.json()
            if response.status_code == 202:
                print(f"Retrying in {delay} seconds...")
                retry_count += 1
                time.sleep(delay)
                delay *= 2
        return report
            
    except Exception as error:
        print(error)


# Bind All 3 APIs together
def getCreditReport(user_id, server_token, app_key):
    # Token regeneration
    userTokenJson, status = regenrate_token(user_id, app_key, server_token)
    # print(userTokenJson)
    if userTokenJson:
        # Order Credit Report
        orderJson = order_credit_report(user_id, server_token, userTokenJson["userToken"])
        if orderJson:
            # Finally get credit report
            report = retrieve_credit_report(orderJson["reportKey"], orderJson["displayToken"])
            if report:
                return report, 200
            else:
                print("getCreditReport:: f'Failed to Order Credit History for User: {user_id}'")
                raise Exception(f'FAILED_TO_GET_REPORT')
        else:
            print("getCreditReport:: Failed to Order Array reportKey, displayToken")
            raise Exception('FAILED_TO_ORDER')
    else:
        print("getCreditReport:: Invalid Array User Token")
        if status == 403:
            return None, 403
        else:
            raise Exception('INVALID_ARRAY_TOKEN')