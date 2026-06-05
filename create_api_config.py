import configparser
from pathlib import Path


def setup_apis() -> None:
    config = configparser.ConfigParser()
    config["APIs"] = {
        "google_search_key": "YOUR_GOOGLE_API_KEY",
        "google_cse_id": "YOUR_CUSTOM_SEARCH_ENGINE_ID",
        "bing_api_key": "YOUR_BING_API_KEY",
        "serpapi_key": "YOUR_SERPAPI_KEY",
        "pinterest_token": "YOUR_PINTEREST_TOKEN",
    }

    path = Path("api_config.ini")
    with path.open("w", encoding="utf-8") as f:
        config.write(f)

    print("API configuration created. Update api_config.ini with your keys.")


if __name__ == "__main__":
    setup_apis()
