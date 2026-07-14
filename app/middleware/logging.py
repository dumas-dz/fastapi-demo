"""请求计时与日志中间件(纯 ASGI 实现)。

采用纯 ASGI 而非 BaseHTTPMiddleware:后者在 Starlette 中存在已知问题
(可能干扰异常处理、有额外开销),纯 ASGI 更轻、更稳,是企业级推荐写法。
"""

import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send


class ProcessTimeMiddleware:
    """记录每个请求耗时,并在响应头写入 X-Process-Time。"""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.time()
        method = scope.get("method", "")
        path = scope.get("path", "")
        print(f"收到请求: {method} {path}")

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                process_time = time.time() - start
                print(f"请求完成: {process_time:.4f}秒")
                message["headers"] = [
                    *message.get("headers", []),
                    (b"x-process-time", str(process_time).encode()),
                ]
            await send(message)

        await self.app(scope, receive, send_wrapper)
