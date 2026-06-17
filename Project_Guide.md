# Phase 1

## Why Start Here (Not with Hardware)?

Most tutorials tell you to buy hardware first. That's wrong for this project.

<b>The smartest move</b>: build the data analysis and LLM coaching layer FIRST using real data from your Noise watch. Here's why:

1. You already have real health data on your wrist
2. The LLM coach is the hardest, most interesting layer — start there
3. When your ESP32 arrives, you just swap out the data source
4. You'll understand what "good health data" looks like before you try to build a sensor that produces it

This is how professional ML engineers think: build the full pipeline with existing data, then replace the data source with your own hardware.

## Step 1 - Export Your Noise Watch Data

Open the Noise Health app on your phone.

Look for one of these options (varies by app version):
• Profile → Data Export → Export as CSV
• Settings → Privacy → Export my data
• Health Reports → Share / Export

What you should get: A CSV or ZIP file with columns like:
  date, time, heart_rate, steps, calories, sleep_start, sleep_end, spo2

Transfer this file to your laptop (email yourself, Google Drive, USB cable).
Save it in: health_ai_project/data/noise_export.csv

If you can't find export: The Noise app may sync to Google Fit or Apple Health.
Export from there instead — same idea.

## Alternative: Loading Noise Watch Data Via Google Fit Synced Noise Watch Data

To load Google Fit data continuously at regular intervals, you need to set up a Python application that performs two main tasks:
1. **Handles OAuth 2.0 Authentication:** An initial web-based authentication flow to grant permission, which provides a **Refresh Token**. This refresh token allows your server to request new **Access Tokens** without requiring user intervention.
2. **Runs a Background Polling Service:** A background thread that uses the refresh token to periodically fetch fitness metrics (like step count) from the Google Fit REST API.

Below is a complete guide and the code to implement this setup.

---

### Step 1: Configure Google Cloud Console

Before running the Python code, you must register your application with Google:

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project or select an existing one.
3. In the left sidebar, go to **APIs & Services** > **Library**, search for **Fitness API**, and click **Enable**.
4. Configure the **OAuth Consent Screen**:
   * Choose **External** user type.
   * Provide the required app details (app name, email, etc.).
   * Under **Scopes**, add `.../auth/fitness.activity.read` (or others if you need heart rate, location, etc.).
   * Under **Audience** > **Test Users**, add the Google email address you want to fetch data from. (Crucial because your app is in "Testing" mode).
5. Create credentials:
   * Go to **APIs & Services** > **Credentials**.
   * Click **Create Credentials** > **OAuth client ID**.
   * Set Application type to **Web application**.
   * Under **Authorized redirect URIs**, add: `http://localhost:5000/oauth2callback`
   * Click **Create** and download the JSON file. Rename this file to `client_secret.json` and save it in your project directory.

---

### Step 2: Install Required Libraries

Install the Google authentication libraries, Flask (for the OAuth flow), and the HTTP requests library:

```bash
pip install Flask requests google-auth-oauthlib google-auth
```

---

### Step 3: Write the Python Server Code

Create a file named `server.py` and paste the following code. It runs a lightweight Flask server for authentication alongside a background thread that fetches step count data every 15 minutes.

```python
import os
import time
import threading
import datetime
import requests
from flask import Flask, redirect, request, url_for
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# Flask App Configuration
app = Flask(__name__)
# Ensure you set this environment variable for local testing over HTTP
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

CLIENT_SECRETS_FILE = "client_secret.json"
TOKEN_FILE = "token.json"
# We only request read permission for activity/steps
SCOPES = ['https://www.googleapis.com/auth/fitness.activity.read']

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

def fetch_google_fit_data():
    """
    Runs in a background thread. Periodically refreshes tokens and 
    requests daily step counts from the Google Fit API.
    """
    polling_interval_seconds = 900  # Fetch every 15 minutes (900 seconds)

    while True:
        creds = load_credentials()
        if creds:
            try:
                # Refresh access token if expired
                if creds.expired and creds.refresh_token:
                    print("[Background Thread] Token expired. Refreshing token...")
                    creds.refresh(Request())
                    save_credentials(creds)

                # Define the time range (e.g., from midnight to current time)
                now = datetime.datetime.now()
                midnight = datetime.datetime.combine(now.date(), datetime.time.min)
                
                # Convert times to milliseconds since epoch
                end_time_ms = int(now.timestamp() * 1000)
                start_time_ms = int(midnight.timestamp() * 1000)

                headers = {
                    'Authorization': f'Bearer {creds.token}',
                    'Content-Type': 'application/json'
                }

                # Construct aggregate query payload for steps
                payload = {
                    "aggregateBy": [{
                        "dataTypeName": "com.google.step_count.delta",
                        "dataSourceId": "derived:com.google.step_count.delta:com.google.android.gms:estimated_steps"
                    }],
                    "bucketByTime": { "durationMillis": 86400000 }, # Group by 24 hours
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
                    steps = 0
                    try:
                        # Parse the step count from nested JSON structure
                        for bucket in data.get('bucket', []):
                            for dataset in bucket.get('dataset', []):
                                for point in dataset.get('point', []):
                                    for val in point.get('value', []):
                                        if 'intVal' in val:
                                            steps += val['intVal']
                    except Exception as parse_error:
                        print(f"[Background Thread] Error parsing response: {parse_error}")

                    print(f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Success! Today's Steps so far: {steps}")
                else:
                    print(f"[Background Thread] Failed to fetch data: {response.status_code} - {response.text}")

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
        include_granted_scopes='true'
    )
    return redirect(authorization_url)

@app.route('/oauth2callback')
def oauth2callback():
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES)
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

    # Run Flask server (use_reloader=False prevents the background thread from running twice)
    app.run(host='localhost', port=5000, use_reloader=False)
```

---

### Step 4: Running the Code and Authenticating

1. Place your `client_secret.json` in the same directory as `server.py`.
2. Run the script:
   ```bash
   python server.py
   ```
3. Open your browser and go to `http://localhost:5000/`.
4. Click **Authorize Google Fit**.
5. Log in with the Google Account that is listed under the "Test Users" in your Google Cloud Consent screen.
6. Once authorization is completed, you should see: *"Authentication complete! You can close this window."*
7. In your terminal, the background worker will detect the newly created `token.json` file, refresh access tokens automatically, and begin printing step metrics to the terminal window every 15 minutes.