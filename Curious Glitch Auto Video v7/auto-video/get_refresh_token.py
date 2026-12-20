"""Run this ONCE on your own computer to get a YouTube refresh token.

1. Put your downloaded OAuth file next to this script and name it client_secret.json
2. pip install google-auth-oauthlib
3. python get_refresh_token.py
4. A browser opens: log in with the Google account that owns the YouTube channel, click Allow.
5. Copy the three values it prints into GitHub Secrets. Never share them in chat.
"""
import json
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

with open("client_secret.json") as f:
    cfg = json.load(f)
cfg = cfg.get("installed") or cfg.get("web")

print("\nAdd these as GitHub Secrets (Settings > Secrets and variables > Actions):\n")
print("YT_CLIENT_ID     =", cfg["client_id"])
print("YT_CLIENT_SECRET =", cfg["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
