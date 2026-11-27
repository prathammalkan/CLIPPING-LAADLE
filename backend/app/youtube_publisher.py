"""ClipForge Free Direct YouTube Shorts Publishing Engine ($0 / Zero-Bill Alternative).
Uses official Google Cloud OAuth2 Client (`google-api-python-client`) with zero third-party fees.
Free Quota: 10,000 units/day (~6 full HD Shorts/day).
"""
from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from . import ffutils

router = APIRouter(prefix="/api/publish/youtube", tags=["youtube_publisher"])

DATA = ffutils.DATA
OAUTH_FILE = DATA / "youtube_oauth.json"
CLIENT_SECRETS_FILE = DATA / "youtube_client_secret.json"

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]


def _load_oauth_credentials():
    if not OAUTH_FILE.exists():
        return None
    try:
        from google.oauth2.credentials import Credentials
        info = json.loads(OAUTH_FILE.read_text(encoding="utf-8"))
        creds = Credentials.from_authorized_user_info(info, SCOPES)
        return creds
    except Exception:
        return None


def _get_youtube_service():
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request

    creds = _load_oauth_credentials()
    if not creds:
        return None
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            # Save refreshed credentials
            OAUTH_FILE.write_text(creds.to_json(), encoding="utf-8")
        except Exception:
            return None
    return build("youtube", "v3", credentials=creds)


def _ensure_client_secrets_from_env() -> None:
    """Auto-materialize client_secret JSON from YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET in .env.local."""
    if CLIENT_SECRETS_FILE.exists():
        return
    c_id = (os.getenv("YOUTUBE_CLIENT_ID") or "").strip()
    c_sec = (os.getenv("YOUTUBE_CLIENT_SECRET") or "").strip()
    if not c_id or not c_sec:
        return
    callback_urls = [
        "http://localhost:8000/api/publish/youtube/callback",
        "http://127.0.0.1:8000/api/publish/youtube/callback",
        "http://localhost",
        "urn:ietf:wg:oauth:2.0:oob",
    ]
    data = {
        "installed": {
            "client_id": c_id,
            "client_secret": c_sec,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": callback_urls,
        },
        "web": {
            "client_id": c_id,
            "client_secret": c_sec,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": callback_urls,
        },
    }
    CLIENT_SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    CLIENT_SECRETS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


@router.get("/status")
def youtube_status():
    """Check whether YouTube OAuth is connected and retrieve channel details."""
    _ensure_client_secrets_from_env()
    creds = _load_oauth_credentials()
    if not creds:
        return {
            "connected": False,
            "has_client_secrets": CLIENT_SECRETS_FILE.exists() or bool(os.getenv("YOUTUBE_CLIENT_ID")),
            "channel_title": None,
            "quota_status": "Free 10,000 units/day ready to connect",
        }
    try:
        service = _get_youtube_service()
        if not service:
            return {"connected": False, "has_client_secrets": True, "channel_title": None}
        r = service.channels().list(part="snippet,statistics", mine=True).execute()
        items = r.get("items", [])
        if items:
            ch = items[0]["snippet"]
            return {
                "connected": True,
                "channel_id": items[0]["id"],
                "channel_title": ch.get("title"),
                "channel_thumb": ch.get("thumbnails", {}).get("default", {}).get("url"),
                "custom_url": ch.get("customUrl"),
            }
        return {"connected": True, "channel_title": "Connected Channel"}
    except Exception as e:
        return {"connected": False, "error": str(e)}


class ClientSecretsConfig(BaseModel):
    client_id: str
    client_secret: str
    redirect_uri: str = "urn:ietf:wg:oauth:2.0:oob"


@router.post("/configure-credentials")
def configure_client_secrets(b: ClientSecretsConfig):
    """Save Google Cloud Console OAuth Client ID and Secret."""
    c_id = b.client_id.strip()
    c_sec = b.client_secret.strip()
    if not c_id or not c_sec:
        raise HTTPException(400, "client_id and client_secret are required")

    callback_urls = [
        "http://localhost:8000/api/publish/youtube/callback",
        "http://127.0.0.1:8000/api/publish/youtube/callback",
        "http://localhost",
        b.redirect_uri,
    ]
    data = {
        "installed": {
            "client_id": c_id,
            "client_secret": c_sec,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": callback_urls,
        },
        "web": {
            "client_id": c_id,
            "client_secret": c_sec,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": callback_urls,
        },
    }
    CLIENT_SECRETS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"ok": True, "message": "Saved Google OAuth credentials"}


@router.get("/auth-url")
def get_auth_url(flow_type: str = "auto"):
    """Generate YouTube OAuth2 consent URL (supports both web redirect callback and desktop OOB)."""
    _ensure_client_secrets_from_env()
    if not CLIENT_SECRETS_FILE.exists():
        raise HTTPException(400, "Configure Google Client ID & Secret in Settings first")

    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_FILE), SCOPES)

    raw_cfg = json.loads(CLIENT_SECRETS_FILE.read_text(encoding="utf-8"))
    is_web = "web" in raw_cfg and "installed" not in raw_cfg

    if flow_type == "web" or (flow_type == "auto" and is_web):
        flow.redirect_uri = "http://localhost:8000/api/publish/youtube/callback"
    else:
        flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"

    auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
    return {"auth_url": auth_url, "redirect_uri": flow.redirect_uri}


@router.get("/callback")
def oauth_callback(code: str = "", error: str = ""):
    """Automatic Google OAuth2 browser callback handler."""
    if error:
        return HTMLResponse(f"""
        <!DOCTYPE html><html><body style="font-family:sans-serif;background:#09090b;color:#ef4444;text-align:center;padding:50px;">
        <h2>Google Authentication Error</h2><p>{error}</p></body></html>
        """)
    if not code:
        return HTMLResponse("""
        <!DOCTYPE html><html><body style="font-family:sans-serif;background:#09090b;color:#ef4444;text-align:center;padding:50px;">
        <h2>Missing authorization code</h2></body></html>
        """)

    from google_auth_oauthlib.flow import InstalledAppFlow
    candidates = [
        "http://localhost:8000/api/publish/youtube/callback",
        "http://127.0.0.1:8000/api/publish/youtube/callback",
        "http://localhost",
        "urn:ietf:wg:oauth:2.0:oob",
    ]
    for r_uri in candidates:
        try:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_FILE), SCOPES)
            flow.redirect_uri = r_uri
            flow.fetch_token(code=code)
            creds = flow.credentials
            OAUTH_FILE.write_text(creds.to_json(), encoding="utf-8")
            frontend_home = (os.getenv("FRONTEND_URL") or "http://localhost:5173").strip()
            return HTMLResponse(f"""
            <!DOCTYPE html>
            <html>
            <head><title>YouTube Connected</title></head>
            <body style="font-family:Inter,system-ui,sans-serif;background:#09090b;color:#f4f4f6;display:flex;align-items:center;justify-content:center;height:90vh;margin:0;">
                <div style="background:#111115;border:1px solid #27272f;border-radius:14px;padding:36px 44px;text-align:center;max-width:420px;box-shadow:0 20px 40px rgba(0,0,0,0.5);">
                    <div style="font-size:44px;margin-bottom:12px;">🎉</div>
                    <h2 style="color:#22c55e;margin:0 0 8px;">YouTube Connected!</h2>
                    <p style="color:#a1a1aa;font-size:14px;line-height:1.5;">Your YouTube channel has been authenticated successfully in ClipForge Studio.</p>
                    <div style="margin-top:24px;">
                        <a href="{frontend_home}" style="display:inline-block;background:#6366f1;color:#fff;text-decoration:none;font-weight:600;padding:10px 22px;border-radius:8px;font-size:14px;">Return to ClipForge PWA</a>
                    </div>
                    <script>
                        setTimeout(() => {{ if (window.opener) {{ window.close(); }} else {{ window.location.href = {json.dumps(frontend_home)}; }} }}, 2200);
                    </script>
                </div>
            </body>
            </html>
            """)
        except Exception:
            continue

    return HTMLResponse("<h3>Could not exchange token. Please try again.</h3>")


class AuthCodeReq(BaseModel):
    code: str


@router.post("/exchange-code")
def exchange_code(b: AuthCodeReq):
    """Exchange authorization code for persistent refresh token (supports OOB and localhost redirect URIs)."""
    code = b.code.strip()
    if not code:
        raise HTTPException(400, "Authorization code is required")
    if not CLIENT_SECRETS_FILE.exists():
        raise HTTPException(400, "Client secrets file missing")

    from google_auth_oauthlib.flow import InstalledAppFlow
    last_err = None
    candidates = [
        "urn:ietf:wg:oauth:2.0:oob",
        "http://localhost:8000/api/publish/youtube/callback",
        "http://127.0.0.1:8000/api/publish/youtube/callback",
        "http://localhost",
    ]
    for r_uri in candidates:
        try:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_FILE), SCOPES)
            flow.redirect_uri = r_uri
            flow.fetch_token(code=code)
            creds = flow.credentials
            OAUTH_FILE.write_text(creds.to_json(), encoding="utf-8")
            return {"ok": True, "message": "Successfully connected to YouTube!"}
        except Exception as e:
            last_err = e

    raise HTTPException(400, f"Token exchange failed: {str(last_err)}")


@router.post("/disconnect")
def disconnect_youtube():
    """Disconnect YouTube account and remove saved OAuth tokens."""
    if OAUTH_FILE.exists():
        OAUTH_FILE.unlink()
    return {"ok": True, "message": "YouTube disconnected"}


class UploadReq(BaseModel):
    video_path: str
    title: str
    description: Optional[str] = ""
    tags: Optional[list[str]] = []
    privacy_status: str = "public"  # public | unlisted | private
    is_short: bool = True


@router.post("/upload")
def upload_youtube_short(b: UploadReq):
    """Publish video directly to YouTube Shorts with official metadata."""
    service = _get_youtube_service()
    if not service:
        raise HTTPException(401, "YouTube account is not connected. Connect in Settings or YouTube Publishing Kit.")

    raw_path = b.video_path.strip()
    if raw_path.startswith("/api/neon/media/"):
        rel = raw_path[len("/api/neon/media/"):].lstrip("/")
        raw_path = f"/media/neon_jobs/{rel}"
    try:
        in_file = ffutils.safe_data_path(raw_path)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if not in_file.exists():
        raise HTTPException(404, f"Video file not found: {raw_path}")

    # Ensure title contains #Shorts if is_short is True
    title = b.title.strip()
    if b.is_short and "#Shorts" not in title and "#shorts" not in title:
        title = f"{title} #Shorts"

    desc = (b.description or "").strip()
    if b.is_short and "#Shorts" not in desc and "#shorts" not in desc:
        desc = f"{desc}\n\n#Shorts #Viral"

    tags = list(b.tags or [])
    if b.is_short and "Shorts" not in tags:
        tags.extend(["Shorts", "Viral", "YouTubeShorts"])

    body = {
        "snippet": {
            "title": title[:100],
            "description": desc[:5000],
            "tags": tags[:25],
            "categoryId": "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": b.privacy_status if b.privacy_status in ("public", "unlisted", "private") else "unlisted",
            "selfDeclaredMadeForKids": False,
        },
    }

    from googleapiclient.http import MediaFileUpload
    media = MediaFileUpload(str(in_file), mimetype="video/mp4", resumable=True, chunksize=1024 * 1024 * 4)

    request = service.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()

    vid_id = response.get("id")
    shorts_url = f"https://youtube.com/shorts/{vid_id}"
    watch_url = f"https://youtu.be/{vid_id}"

    return {
        "ok": True,
        "video_id": vid_id,
        "shorts_url": shorts_url,
        "watch_url": watch_url,
        "title": title,
        "privacy": b.privacy_status,
    }
