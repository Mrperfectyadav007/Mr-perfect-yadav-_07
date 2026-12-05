import json
import os
import re
from http.server import BaseHTTPRequestHandler
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

API_BASE = os.environ.get("BETA_API_URL", "https://betaapi.tech").rstrip("/")
API_KEY = os.environ.get("BETA_API_KEY", "")
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")

def extract_video_id(value):
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if host == "youtu.be":
        candidate = parsed.path.strip("/").split("/")[0]
    elif host == "youtube.com" or host.endswith(".youtube.com"):
        candidate = parse_qs(parsed.query).get("v", [""])[0]
        if not candidate and parsed.path.startswith(("/shorts/", "/embed/")):
            candidate = parsed.path.split("/")[2]
    else:
        return ""
    return candidate if VIDEO_ID_RE.fullmatch(candidate or "") else ""

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        media_type = params.get("type", ["audio"])[0].lower()
        video_url = params.get("url", [""])[0]
        if media_type not in ("audio", "video"):
            return self.reply(400, b"Invalid type. Use audio or video.")
        video_id = extract_video_id(video_url)
        if not video_id:
            return self.reply(400, b"Invalid YouTube URL.")
        if not API_KEY:
            return self.reply(503, b"Server setup incomplete: BETA_API_KEY is not configured.")

        endpoint = "/v1/media/audio" if media_type == "audio" else "/v1/media/video"
        query = {"id": video_id, "api_key": API_KEY}
        if media_type == "audio":
            query.update({"format": "mp3", "bitrate": "320"})
        else:
            query.update({"quality": "720p"})
        from urllib.parse import urlencode
        request_url = API_BASE + endpoint + "?" + urlencode(query)
        request = Request(request_url, headers={"X-API-Key": API_KEY, "User-Agent": "MRPerfectYadavMusic/1.0"})
        try:
            with urlopen(request, timeout=90) as response:
                content_type = response.headers.get("Content-Type", "").lower()
                if "json" in content_type:
                    payload = json.loads(response.read(1024 * 1024).decode("utf-8"))
                    download_url = (payload.get("download_url") or payload.get("url") or
                                    payload.get("audio_url") or payload.get("video_url") or
                                    payload.get("stream_url"))
                    if not download_url:
                        return self.reply(502, b"Beta API response did not contain a download URL.")
                    target = urlparse(download_url)
                    if target.scheme != "https" or not target.hostname:
                        return self.reply(502, b"Beta API returned an invalid download URL.")
                    self.send_response(302)
                    self.send_header("Location", download_url)
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    return
                data = response.read(45 * 1024 * 1024 + 1)
                if len(data) > 45 * 1024 * 1024:
                    return self.reply(413, b"File exceeds the 45 MB serverless limit.")
                ext = "mp3" if media_type == "audio" else "mp4"
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg" if ext == "mp3" else "video/mp4")
                self.send_header("Content-Disposition", f'attachment; filename="{video_id}.{ext}"')
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(data)
        except HTTPError as exc:
            detail = exc.read(500)
            self.reply(502, b"Beta API error: " + detail)
        except (URLError, TimeoutError, ValueError) as exc:
            self.reply(502, ("Download service error: " + str(exc)).encode("utf-8"))

    def reply(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
