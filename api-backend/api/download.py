import json
import os
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BETA_API_URL = os.environ.get("BETA_API_URL", "https://betaapi.tech").rstrip("/")
BETA_API_KEY = os.environ.get("BETA_API_KEY", "")
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")


def extract_video_id(value):
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if host in ("youtu.be", "www.youtu.be"):
        video_id = parsed.path.strip("/").split("/")[0]
    elif host.endswith("youtube.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        else:
            parts = [part for part in parsed.path.split("/") if part]
            video_id = parts[1] if len(parts) >= 2 and parts[0] in ("shorts", "embed", "live") else ""
    else:
        return ""
    return video_id if VIDEO_ID_RE.fullmatch(video_id or "") else ""


def json_response(handler, status, payload):
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        media_type = params.get("type", ["audio"])[0].lower()
        video_url = params.get("url", [""])[0]

        if media_type not in ("audio", "video"):
            return json_response(self, 400, {"error": "type must be audio or video"})
        video_id = extract_video_id(video_url)
        if not video_id:
            return json_response(self, 400, {"error": "Valid YouTube video URL required"})
        if not BETA_API_KEY:
            return json_response(self, 503, {"error": "Backend is missing BETA_API_KEY environment variable"})

        endpoint = "/v1/media/audio" if media_type == "audio" else "/v1/media/video"
        query = {
            "id": video_id,
            "api_key": BETA_API_KEY,
        }
        if media_type == "audio":
            query.update({"format": "mp3", "bitrate": "320"})
        else:
            query.update({"quality": "720p"})

        from urllib.parse import urlencode
        request_url = BETA_API_URL + endpoint + "?" + urlencode(query)
        headers = {"X-API-Key": BETA_API_KEY, "User-Agent": "MR-Perfect-Yadav-Music/1.0"}

        try:
            req = Request(request_url, headers=headers)
            with urlopen(req, timeout=50) as response:
                content_type = response.headers.get("Content-Type", "").lower()
                payload = response.read()

            if "application/json" in content_type:
                data = json.loads(payload.decode("utf-8"))
                download_url = (
                    data.get("download_url") or data.get("url") or
                    data.get("audio_url") or data.get("video_url") or
                    data.get("stream_url")
                )
                if not download_url:
                    return json_response(self, 502, {"error": "Provider did not return a download URL"})
                parsed_download = urlparse(download_url)
                if parsed_download.scheme != "https" or not parsed_download.hostname:
                    return json_response(self, 502, {"error": "Provider returned an invalid download URL"})
                file_req = Request(download_url, headers={"User-Agent": "MR-Perfect-Yadav-Music/1.0"})
                with urlopen(file_req, timeout=50) as file_response:
                    payload = file_response.read()
                    content_type = file_response.headers.get("Content-Type", "").lower()

            expected_ext = "mp3" if media_type == "audio" else "mp4"
            if not payload:
                return json_response(self, 502, {"error": "Provider returned an empty file"})
            mime = "audio/mpeg" if media_type == "audio" else "video/mp4"
            if content_type and not (content_type.startswith(mime) or content_type.startswith("application/octet-stream")):
                return json_response(self, 502, {"error": "Provider returned an unexpected content type"})
            filename = f"{video_id}.{expected_ext}"
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
        except HTTPError as exc:
            return json_response(self, 502, {"error": f"Media provider HTTP {exc.code}"})
        except (URLError, TimeoutError):
            return json_response(self, 504, {"error": "Media provider timed out or is unavailable"})
        except Exception:
            return json_response(self, 500, {"error": "Download service failed; check server logs"})

    def log_message(self, format, *args):
        print("[MPY Music API] " + (format % args))
