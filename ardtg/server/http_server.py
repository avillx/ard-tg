import json
from abc import ABC, abstractmethod
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TYPE_CHECKING, Any, override

if TYPE_CHECKING:
    import logging
    from email.message import Message

# The bot must accept webhook and attach calls from outside, so listen on every interface.
_SERVER_HOST = "0.0.0.0"  # noqa: S104
_SERVER_PORT = 8443
HTTP_STATUS_OK = 200
HTTP_STATUS_BAD_REQUEST = 400
HTTP_STATUS_FORBIDDEN = 403
HTTP_STATUS_NOT_FOUND = 404
HTTP_STATUS_INTERNAL_ERROR = 500


class HTTPServerError(Exception):
    pass


class Response:
    _code: int

    def __init__(self, code: int) -> None:
        self._code = code

    def send(self, hanlder: BaseHTTPRequestHandler) -> None:
        hanlder.send_response(self._code)
        hanlder.end_headers()


class ErrorResponse(Response):
    _problem: str

    def __init__(self, code: int, problem: str) -> None:
        super().__init__(code)
        self._problem = problem

    @override
    def send(self, hanlder: BaseHTTPRequestHandler) -> None:
        hanlder.send_error(code=self._code, explain=self._problem)
        hanlder.end_headers()


class JSONResponse(Response):
    _content: dict[str, Any]  # pyright: ignore[reportExplicitAny]

    def __init__(self, code: int, content: dict[str, Any]) -> None:  # pyright: ignore[reportExplicitAny]
        super().__init__(code)
        self._content = content

    @override
    def send(self, hanlder: BaseHTTPRequestHandler) -> None:
        response_body = json.dumps(self._content).encode("utf-8")

        hanlder.send_response(self._code)
        hanlder.send_header("Content-type", "application/json")
        hanlder.send_header("Content-Length", str(len(response_body)))
        hanlder.end_headers()

        _ = hanlder.wfile.write(response_body)


class EndpointHandler(ABC):
    @abstractmethod
    def handle(self, headers: Message[str, str], body: bytes) -> Response:
        pass


class ServeError(Exception):
    pass


class NiceHTTPServer:
    _logger: logging.Logger
    _get_routes: dict[str, EndpointHandler]
    _post_routes: dict[str, EndpointHandler]
    _no_log_routes: list[str]

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger.getChild("NiceHTTPServer")
        self._get_routes = {}
        self._post_routes = {}
        self._no_log_routes = []

    def get(self, endpoint: str, handler: EndpointHandler, *, log: bool = True) -> None:
        self._get_routes[endpoint] = handler
        if not log:
            self._no_log_routes.append(endpoint)

    def post(self, endpoint: str, handler: EndpointHandler, *, log: bool = True) -> None:
        self._post_routes[endpoint] = handler
        if not log:
            self._no_log_routes.append(endpoint)

    def serve_forever(self) -> None:
        try:
            stdlib_server = self._build_ugly_stdlib_server()
            stdlib_server.serve_forever()
        except Exception as err:
            self._logger.error("serve error: %s", err)
            raise ServeError from err

    def _build_ugly_stdlib_server(self) -> ThreadingHTTPServer:
        get_routes = self._get_routes
        post_routes = self._post_routes
        logger = self._logger.getChild("HTTPRequestHandler")
        no_log_routes = self._no_log_routes

        class HTTPRequestHandler(BaseHTTPRequestHandler):
            def __init__(self, request, client_address, server) -> None:  # noqa: ANN001 - any way just expose trough
                super().__init__(request, client_address, server)

            def do_GET(self) -> None:
                self.respond_with_routes(get_routes)

            def do_POST(self) -> None:
                self.respond_with_routes(post_routes)

            def respond_with_routes(self, handler_map: dict[str, EndpointHandler]) -> None:
                handler = handler_map.get(self.path)
                if handler is None:
                    self.send_response(HTTP_STATUS_NOT_FOUND)
                    self.end_headers()
                    return

                length = int(self.headers.get("Content-Length", 0))
                try:
                    response = handler.handle(self.headers, self.rfile.read(length))
                except Exception as err:  # noqa: BLE001
                    logger.error("endpoint: %s. handle request problem: %s", self.path, err)
                    self.send_response(HTTP_STATUS_INTERNAL_ERROR)
                    self.end_headers()
                else:
                    response.send(self)

            @override
            def log_message(self, format: str, *args) -> None:  # noqa: ANN002 - stdlib class singature problem
                if no_log_routes.count(self.path) > 0:
                    return
                logger.info(format, *args)

        return ThreadingHTTPServer((_SERVER_HOST, _SERVER_PORT), HTTPRequestHandler)
