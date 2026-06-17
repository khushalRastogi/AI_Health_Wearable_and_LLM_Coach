"""
Google Fit Server
A lightweight Flask server for authentication alongside a background thread that fetches step count data every 15 minutes.

Run: 
python -um health_ai_project.backend.google_fit_server

Author: Khushal
Date: 2026-06-17
Version: 1.2.0
"""
import os
import time
import threading
import datetime
import requests
from flask import Flask, session, redirect, request, url_for
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# Flask App Configuration
app = Flask(__name__)

app.secret_key = "9bfd3e1451f0f9b6e82c8f8ab3a08fb6f59bf5428a115858000b9a89660fe732"

# Ensure you set this environment variable for local testing over HTTP
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

CLIENT_SECRETS_FILE = "auth_keys/google_auth_client_secret.json"
TOKEN_FILE = "auth_keys/token.json"

# All requested Google Fit read permissions
SCOPES = [
    'https://www.googleapis.com/auth/fitness.activity.read',
    'https://www.googleapis.com/auth/fitness.blood_pressure.read',
    'https://www.googleapis.com/auth/fitness.body.read',
    'https://www.googleapis.com/auth/fitness.heart_rate.read',
    'https://www.googleapis.com/auth/fitness.body_temperature.read',
    'https://www.googleapis.com/auth/fitness.location.read',
    'https://www.googleapis.com/auth/fitness.nutrition.read',
    'https://www.googleapis.com/auth/fitness.oxygen_saturation.read',
    'https://www.googleapis.com/auth/fitness.sleep.read'
]

# -----------------------------------------------------------------------------
# Helper Functions for Token Management
# -----------------------------------------------------------------------------

def save_credentials(creds):
    """Saves OAuth credentials to a local JSON file."""
    with open(TOKEN_FILE, 'w') as token_file:
        token_file.write(creds.to_json())

def load_credentials():
    """Loads saved credentials if they exist."""
    if os.path.exists(TOKEN_FILE):
        return Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    return None

# -----------------------------------------------------------------------------
# Background Worker: Periodic Google Fit Poller
# -----------------------------------------------------------------------------

def parse_and_print_fit_data_single(metric_name, data):
    """Parses and prints a single metric's returned aggregate data."""
    buckets = data.get('bucket', [])
    if not buckets:
        return

    for bucket in buckets:
        for dataset in bucket.get('dataset', []):
            points = dataset.get('point', [])
            if not points:
                continue
                
            print(f"  Metric: {metric_name}")
            for point in points:
                start_time = datetime.datetime.fromtimestamp(int(point.get('startTimeNanos', 0)) / 1e9)
                end_time = datetime.datetime.fromtimestamp(int(point.get('endTimeNanos', 0)) / 1e9)
                
                val_list = []
                for val in point.get('value', []):
                    if 'intVal' in val:
                        val_list.append(f"{val['intVal']} (int)")
                    elif 'fpVal' in val:
                        val_list.append(f"{val['fpVal']:.2f} (float)")
                    elif 'stringVal' in val:
                        val_list.append(f"'{val['stringVal']}' (string)")
                    elif 'mapVal' in val:
                        val_list.append(f"{val['mapVal']} (map)")
                    else:
                        val_list.append(f"{val} (unknown)")
                
                print(f"    [{start_time.strftime('%H:%M:%S')} - {end_time.strftime('%H:%M:%S')}] Values: {', '.join(val_list)}")
                print("----------------------------------------------------------")

def fetch_google_fit_data():
    """
    Runs in a background thread. Periodically refreshes tokens and 
    requests health/fitness metrics from the Google Fit API.
    Queries each data type individually to prevent one unchecked permission 
    from blocking the retrieval of other authorized metrics.
    """
    polling_interval_seconds = 900  # Fetch every 15 minutes (900 seconds)

    # Dictionary of metrics mapping readable names to aggregate datatypes
    metrics_to_query = [
        {"name": "Steps", "type": "com.google.step_count.delta"},
        {"name": "Blood Pressure", "type": "com.google.blood_pressure"},
        {"name": "Weight", "type": "com.google.weight"},
        {"name": "Heart Rate", "type": "com.google.heart_rate.bpm"},
        {"name": "Body Temperature", "type": "com.google.body.temperature"},
        {"name": "Distance", "type": "com.google.distance.delta"},
        {"name": "Nutrition", "type": "com.google.nutrition"},
        {"name": "Oxygen Saturation", "type": "com.google.oxygen_saturation"},
        {"name": "Sleep", "type": "com.google.sleep.segment"}
    ]

    while True:
        creds = load_credentials()
        if creds:
            try:
                # Refresh access token if expired
                if creds.expired and creds.refresh_token:
                    print("[Background Thread] Token expired. Refreshing token...")
                    creds.refresh(Request())
                    save_credentials(creds)

                # Define the time range (midnight to current time)
                now = datetime.datetime.now()
                midnight = datetime.datetime.combine(now.date(), datetime.time.min)
                
                # Convert times to milliseconds since epoch
                end_time_ms = int(now.timestamp() * 1000)
                start_time_ms = int(midnight.timestamp() * 1000)

                headers = {
                    'Authorization': f'Bearer {creds.token}',
                    'Content-Type': 'application/json'
                }

                time.sleep(1.5)
                print(f"\n------- [Data Fetch: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -------")

                # Fetch each metric individually
                for metric in metrics_to_query:
                    payload = {
                        "aggregateBy": [{"dataTypeName": metric["type"]}],
                        "bucketByTime": { "durationMillis": 86400000 },
                        "startTimeMillis": start_time_ms,
                        "endTimeMillis": end_time_ms
                    }

                    response = requests.post(
                        'https://www.googleapis.com/fitness/v1/users/me/dataset:aggregate',
                        headers=headers,
                        json=payload
                    )

                    if response.status_code == 200:
                        data = response.json()
                        parse_and_print_fit_data_single(metric["name"], data)
                    elif response.status_code == 403:
                        # Graceful handling of denied scopes
                        print(f"[Background Thread] Warning: No permission to read '{metric['name']}' (403 Forbidden). "
                              f"Ensure this box was checked during Google consent login.")
                    else:
                        print(f"[Background Thread] Failed to fetch '{metric['name']}': {response.status_code} - {response.text}")

                print(f"\n------- [Data Fetch Complete: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] -------")
            except Exception as e:
                print(f"[Background Thread] An error occurred: {e}")
        else:
            print("[Background Thread] Waiting for user to complete OAuth flow on http://localhost:5000...")

        time.sleep(polling_interval_seconds)

# -----------------------------------------------------------------------------
# Flask Web App Routes (Handles OAuth Consent Flow)
# -----------------------------------------------------------------------------

@app.route('/')
def index():
    creds = load_credentials()
    if creds and creds.valid:
        return "Successfully authenticated! The background thread is now actively pulling data."
    return '<h3>Google Fit Authenticator</h3><p>Click below to grant permissions:</p><a href="/authorize">Authorize Google Fit</a>'

@app.route('/authorize')
def authorize():
    # Set up flow object with correct redirect URI
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES)
    flow.redirect_uri = url_for('oauth2callback', _external=True)
    
    # Request offline access so we get a refresh token
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent' # Forces Google to show screen requesting permissions
    )

    # Store state and code_verifier in the session
    session['state'] = state
    session['code_verifier'] = flow.code_verifier

    return redirect(authorization_url)


@app.route('/oauth2callback')
def oauth2callback():
    state = session.get('state')
    code_verifier = session.get('code_verifier')
    
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES,
        state=state, code_verifier=code_verifier)
    flow.redirect_uri = url_for('oauth2callback', _external=True)

    # Fetch token using authorization response
    flow.fetch_token(authorization_response=request.url)
    creds = flow.credentials
    save_credentials(creds)
    
    return "Authentication complete! You can close this window. The background job will begin soon."

if __name__ == '__main__':
    # Start the background polling thread
    polling_thread = threading.Thread(target=fetch_google_fit_data, daemon=True)
    polling_thread.start()

    # Run Flask server
    app.run(host='localhost', port=5000, use_reloader=False)