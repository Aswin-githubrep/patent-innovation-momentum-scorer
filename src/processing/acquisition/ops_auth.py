
import os
import requests

from dotenv import load_dotenv


# Load credentials from the project root .env file
load_dotenv()


TOKEN_URL = "https://ops.epo.org/3.2/auth/accesstoken"


def get_access_token():

    consumer_key = os.getenv("EPO_CONSUMER_KEY")
    consumer_secret = os.getenv("EPO_CONSUMER_SECRET")

    # Check credentials
    if not consumer_key or not consumer_secret:
        raise ValueError(
            "EPO credentials not found. "
            "Check your .env file."
        )

    # Request OAuth access token
    response = requests.post(
        TOKEN_URL,
        auth=(consumer_key, consumer_secret),
        data={"grant_type": "client_credentials"},
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
        timeout=30
    )

    # Raise an error for unsuccessful HTTP responses
    if not response.ok:
        raise RuntimeError(
            f"EPO authentication failed: "
            f"HTTP {response.status_code}. "
            "Check credentials, app configuration and EPO response."
        )

    token_data = response.json()

    access_token = token_data.get("access_token")

    if not access_token:
        raise RuntimeError(
            "Authentication response did not contain an access token."
        )

    return {
        "access_token": access_token,
        "token_type": token_data.get("token_type"),
        "expires_in": int(token_data.get("expires_in", 0))
    }


if __name__ == "__main__":

    try:
        token_info = get_access_token()

        print("EPO authentication successful!")
        print("Token type:", token_info["token_type"])
        print("Expires in:", token_info["expires_in"], "seconds")
        print("Access token: [HIDDEN]")

    except Exception as error:
        print("Authentication error:", error)
