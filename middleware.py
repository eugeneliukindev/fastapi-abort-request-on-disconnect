import asyncio

from starlette.types import ASGIApp, Message, Receive, Scope, Send
from contextlib import suppress

from .exception import DisconnectedException


class CancelOnDisconnectMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # buffers real receive() messages so the app only ever sees them via queue.get
        queue: asyncio.Queue[Message] = asyncio.Queue()

        async def relay_receive() -> None:
            while True:
                msg = await receive()
                if msg["type"] == "http.disconnect":
                    raise DisconnectedException  # cancels the sibling app task via TaskGroup
                await queue.put(msg)

        with suppress(DisconnectedException):
            async with asyncio.TaskGroup() as tg:
                relay_task = tg.create_task(relay_receive())
                try:
                    await self.app(scope, queue.get, send)
                finally:
                    # app finished on its own; stop relay_receive, which would otherwise
                    # wait forever on the next receive() that may never arrive
                    relay_task.cancel()
