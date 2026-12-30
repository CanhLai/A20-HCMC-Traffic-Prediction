"""Zero-dependency HTTP server for the Đỡ Kẹt TP.HCM Phase 01 mobile UI.

Serves the built React frontend (web/dist) and same-origin API endpoints:
- GET  /api/capabilities
- POST /api/compare

Keeps VIETMAP_API_KEY strictly server-side. Supports SAMPLE (fixture) and
LIVE_ROUTE_PROBE (real route geometry + DK_BACKEND prediction) with zero silent
fallback between modes.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

A20_ROOT = Path(__file__).resolve().parents[2]
if str(A20_ROOT) not in sys.path:
    sys.path.insert(0, str(A20_ROOT))

from mobile_demo.api.m1_fixture_service import (  # noqa: E402
    ClientInputError,
    RouteFetcher,
    RoutingProxyError,
    compare_fixture,
    compare_live_route_probe,
    get_capabilities,
    get_demo_routes,
    validate_as_of,
    validate_mode,
)

MAX_BODY_BYTES = 16_384
ALLOWED_COMPARE_FIELDS = {"input_type", "mode", "as_of", "origin", "destination", "scenario_id"}

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/json", ".json")
mimetypes.add_type("application/manifest+json", ".webmanifest")


def create_handler(
    dist_dir: Path,
    *,
    route_fetcher: RouteFetcher | None = None,
    capabilities_provider: Callable[[], dict[str, Any]] | None = None,
) -> type[BaseHTTPRequestHandler]:
    resolved_dist = dist_dir.resolve()
    caps_fn = capabilities_provider or get_capabilities

    class M1RequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            # Redact query strings and avoid logging coordinates, headers, or tokens.
            raw_path = self.path.split("?", 1)[0]
            status_code = args[1] if len(args) > 1 else "-"
            sys.stderr.write(f"[A20] {self.command} {raw_path} -> {status_code}\n")

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, file_path: Path) -> None:
            content = file_path.read_bytes()
            mime, _ = mimetypes.guess_type(str(file_path))
            content_type = mime or "application/octet-stream"
            if content_type.startswith(("text/", "application/javascript", "application/json")):
                content_type += "; charset=utf-8"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            if file_path.name == "index.html":
                self.send_header("Cache-Control", "no-cache")
            else:
                self.send_header("Cache-Control", "public, max-age=3600")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self) -> None:
            path_only = self.path.split("?", 1)[0]

            if path_only == "/api/capabilities":
                self._send_json(HTTPStatus.OK, caps_fn())
                return

            if path_only == "/api/demo-routes":
                try:
                    self._send_json(HTTPStatus.OK, get_demo_routes())
                except RoutingProxyError as exc:
                    self._send_json(
                        exc.status_code,
                        {
                            "code": exc.code,
                            "message": exc.message,
                            "detail": exc.detail,
                            "can_use_sample": exc.can_use_sample,
                        },
                    )
                except Exception:
                    self._send_json(
                        HTTPStatus.INTERNAL_SERVER_ERROR,
                        {
                            "code": "SERVER_ERROR",
                            "message": "Không thể tải danh mục tuyến mô phỏng lúc này.",
                            "can_use_sample": False,
                        },
                    )
                return

            if path_only.startswith("/api/"):
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {
                        "code": "NOT_FOUND",
                        "message": "Không tìm thấy đường dẫn API yêu cầu.",
                        "detail": "Kiểm tra lại địa chỉ hoặc tải lại ứng dụng.",
                        "can_use_sample": True,
                    },
                )
                return

            if not resolved_dist.is_dir():
                self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {
                        "code": "FRONTEND_NOT_BUILT",
                        "message": "Giao diện chưa được build.",
                        "detail": "Hãy chạy npm.cmd run build trong mobile_demo/web hoặc dùng .\\run_m1.ps1.",
                        "can_use_sample": False,
                    },
                )
                return

            rel = path_only.lstrip("/")
            if not rel:
                rel = "index.html"
            candidate = (resolved_dist / rel).resolve()
            if not candidate.is_relative_to(resolved_dist):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "code": "INVALID_PATH",
                        "message": "Đường dẫn tệp không hợp lệ.",
                        "can_use_sample": False,
                    },
                )
                return

            if candidate.is_file():
                self._send_file(candidate)
                return

            # SPA fallback only for non-asset routes
            if "." not in Path(rel).name:
                index_file = resolved_dist / "index.html"
                if index_file.is_file():
                    self._send_file(index_file)
                    return

            self._send_json(
                HTTPStatus.NOT_FOUND,
                {
                    "code": "NOT_FOUND",
                    "message": "Không tìm thấy tài nguyên yêu cầu.",
                    "can_use_sample": False,
                },
            )

        def do_POST(self) -> None:
            path_only = self.path.split("?", 1)[0]
            if path_only != "/api/compare":
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {
                        "code": "NOT_FOUND",
                        "message": "Không tìm thấy đường dẫn API yêu cầu.",
                        "can_use_sample": True,
                    },
                )
                return

            content_length_raw = self.headers.get("Content-Length")
            try:
                content_length = int(content_length_raw) if content_length_raw is not None else -1
            except ValueError:
                content_length = -1

            if content_length <= 0 or content_length > MAX_BODY_BYTES:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "code": "INVALID_REQUEST",
                        "message": "Dữ liệu yêu cầu không hợp lệ.",
                        "detail": "Nội dung gửi lên trống hoặc vượt quá giới hạn cho phép.",
                        "can_use_sample": True,
                    },
                )
                return

            try:
                raw_bytes = self.rfile.read(content_length)
                payload = json.loads(raw_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "code": "INVALID_REQUEST",
                        "message": "Dữ liệu yêu cầu không đúng định dạng JSON.",
                        "detail": "Vui lòng tải lại trang và thử lại.",
                        "can_use_sample": True,
                    },
                )
                return

            if not isinstance(payload, dict):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "code": "INVALID_REQUEST",
                        "message": "Dữ liệu yêu cầu phải là đối tượng JSON.",
                        "can_use_sample": True,
                    },
                )
                return

            unexpected = set(payload.keys()) - ALLOWED_COMPARE_FIELDS
            if unexpected:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "code": "INVALID_REQUEST",
                        "message": "Yêu cầu chứa trường không được phép.",
                        "detail": "Client không được gửi đường dẫn tệp, khóa API, thời lượng hoặc cờ xác minh.",
                        "can_use_sample": True,
                    },
                )
                return

            input_type = payload.get("input_type")
            mode = payload.get("mode")
            as_of = payload.get("as_of")

            try:
                if input_type not in ("sample", "custom"):
                    raise ClientInputError("Loại yêu cầu phải là sample hoặc custom.")

                # Validate mode and as_of strictly BEFORE branching to sample vs custom.
                valid_mode = validate_mode(mode)
                normalized_as_of = validate_as_of(as_of)

                if input_type == "custom":
                    if "scenario_id" in payload and payload.get("scenario_id") is not None:
                        raise ClientInputError("Không được gửi scenario_id trong chế độ tìm tuyến tùy chọn.")
                    result = compare_live_route_probe(
                        payload.get("origin"),
                        payload.get("destination"),
                        mode=valid_mode,
                        as_of=normalized_as_of,
                        route_fetcher=route_fetcher,
                    )
                    self._send_json(HTTPStatus.OK, result)
                    return

                result = compare_fixture(
                    mode=valid_mode,
                    as_of=normalized_as_of,
                    scenario_id=payload.get("scenario_id"),
                )
                self._send_json(HTTPStatus.OK, result)
                return
            except ClientInputError as exc:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "code": "INVALID_REQUEST",
                        "message": str(exc),
                        "detail": "Kiểm tra lại điểm đi/đến, phương tiện và mốc giờ xuất phát.",
                        "can_use_sample": True,
                    },
                )
            except RoutingProxyError as exc:
                self._send_json(
                    exc.status_code,
                    {
                        "code": exc.code,
                        "message": exc.message,
                        "detail": exc.detail,
                        "can_use_sample": exc.can_use_sample,
                    },
                )
            except Exception:
                # Never leak stack traces, local paths, API keys, or raw exception messages.
                self._send_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {
                        "code": "SERVER_ERROR",
                        "message": "Không thể xử lý yêu cầu lúc này.",
                        "detail": "Đã xảy ra lỗi nội bộ phía máy chủ demo. Vui lòng thử lại sau.",
                        "can_use_sample": True,
                    },
                )

    return M1RequestHandler


def main() -> None:
    parser = argparse.ArgumentParser(description="Đỡ Kẹt TP.HCM Phase 01 demo server")
    parser.add_argument("--host", default="127.0.0.1", help="Địa chỉ lắng nghe (mặc định: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Cổng HTTP (mặc định: 8000)")
    parser.add_argument(
        "--dist",
        default=str(Path(__file__).resolve().parents[1] / "web" / "dist"),
        help="Thư mục frontend đã build",
    )
    args = parser.parse_args()

    dist_dir = Path(args.dist)
    caps = get_capabilities()
    server = ThreadingHTTPServer((args.host, args.port), create_handler(dist_dir))
    print(
        f"Đỡ Kẹt TP.HCM server đang chạy tại http://{args.host}:{args.port} "
        f"(stage={caps['stage']}, backend={caps['backend']})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng máy chủ.", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
