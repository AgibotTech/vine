#!/usr/bin/env python3
"""Static file server with HTTP byte-range support (required for scrubbing long MP4s)."""

import argparse
import os
import re
from http import HTTPStatus
from http.server import HTTPServer, SimpleHTTPRequestHandler

BYTE_RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


class ByteRangeRequestHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_head(self):
        path = self.translate_path(self.path.split("?", 1)[0])
        if not os.path.isfile(path):
            return super().send_head()

        ctype = self.guess_type(path)
        try:
            file_obj = open(path, "rb")
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return None

        size = os.fstat(file_obj.fileno()).st_size
        range_header = self.headers.get("Range")

        if range_header:
            match = BYTE_RANGE_RE.match(range_header.strip())
            if match:
                start_s, end_s = match.group(1), match.group(2)
                start = int(start_s) if start_s else 0
                end = int(end_s) if end_s else size - 1
                end = min(end, size - 1)
                if start > end or start >= size:
                    self.send_error(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    file_obj.close()
                    return None
                self.send_response(HTTPStatus.PARTIAL_CONTENT)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
                self.send_header("Content-Length", str(end - start + 1))
                self.end_headers()
                file_obj.seek(start)
                return file_obj

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.end_headers()
        return file_obj


def main():
    parser = argparse.ArgumentParser(
        description="Serve this project with byte-range support so videos can be scrubbed."
    )
    parser.add_argument("-p", "--port", type=int, default=8000)
    parser.add_argument(
        "-d",
        "--directory",
        default=".",
        help="Directory to serve (default: current directory)",
    )
    args = parser.parse_args()
    os.chdir(os.path.abspath(args.directory))
    server = HTTPServer(("", args.port), ByteRangeRequestHandler)
    print(
        "Serving %s at http://127.0.0.1:%d/ (Accept-Ranges: bytes)"
        % (os.getcwd(), args.port)
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()