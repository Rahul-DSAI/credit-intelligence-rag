# @Author: 
# @Date: 
# SPDX-FileCopyrightText: © 2024 The Great American Credit Secret LLC
# SPDX-License-Identifier: Proprietary

import os
from dotenv import load_dotenv

# API utils
from pydantic import ValidationError
from fastapi.responses import JSONResponse
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError, HTTPException

from routes.initiate_routes import InitiateRouters
from models.chat_history_manager import ExtendedMongoDBChatMessageHistory

# Load .env configuration
assert load_dotenv(), ".env file is not found."

if os.getenv("PROJECT_ENVIRONMENT") == "production":
    # Production specific code goes here
    pass

# Initiate the FastAPI
app = FastAPI(
    title=os.getenv("PROJECT_NAME"),
    version=os.getenv("PROJECT_VERSION"),
    swagger_ui_parameters={"syntaxHighlight.theme": "arta-dark"},
)

# CORS Middleware Defined
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"],
)


# Custom error handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Get the original 'details' list of errors
    details = exc.errors()
    error_message = ""
    # Add the errors in the message field
    for index, error in enumerate(details):
        error_message += (", " if index > 0 else "") + error["msg"]
    return JSONResponse(
        status_code=400,
        content=jsonable_encoder({"message": error_message, "debug": details}),
    )


@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    # Get the original 'details' list of errors
    details = exc.errors()
    error_message = ""
    # Add the errors in the message field
    for index, error in enumerate(details):
        error_message += (", " if index > 0 else "") + error["msg"]
    return JSONResponse(
        status_code=400,
        content=jsonable_encoder({"message": error_message, "debug": details}),
    )


# Exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"message": exc.detail})


InitiateRouters(app)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app", host="0.0.0.0", port=int(os.getenv("APP_PORT")), reload=True
    )
