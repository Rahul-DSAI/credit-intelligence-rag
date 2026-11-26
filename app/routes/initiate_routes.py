from . import chat_route


class InitiateRouters:
    def __init__(self, app):
        app.include_router(chat_route.router)

