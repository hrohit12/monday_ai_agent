import os
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

MONDAY_API_KEY = os.getenv("MONDAY_API_KEY")
MONDAY_API_URL = "https://api.monday.com/v2"

def fetch_board_items(board_id: str) -> dict:
    """
    Fetches board items, column titles, and values from Monday.com using GraphQL.
    
    Args:
        board_id (str): The ID of the board to fetch data from.
        
    Returns:
        dict: The raw JSON response from the Monday.com API.
        
    Raises:
        Exception: If the API response status code is not 200 or if the response contains errors.
    """
    if not MONDAY_API_KEY:
        raise ValueError("MONDAY_API_KEY is not set in environment variables.")

    api_version = os.getenv("MONDAY_API_VERSION", "2023-10")
    
    headers = {
        "Authorization": MONDAY_API_KEY,
        "API-Version": api_version
    }

    query = """
    query ($boardId: [ID!]) {
      boards (ids: $boardId) {
        name
        items_page {
          items {
            name
            column_values {
              column {
                title
              }
              text
            }
          }
        }
      }
    }
    """
    
    variables = {
        "boardId": [board_id]
    }

    try:
        response = requests.post(
            MONDAY_API_URL, 
            json={"query": query, "variables": variables}, 
            headers=headers,
            timeout=30 # 30 seconds timeout for production readiness
        )
        # Check for HTTP errors
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise Exception(f"Monday API network request failed: {str(e)}")

    data = response.json()

    # Check for GraphQL errors
    if "errors" in data:
        raise Exception(f"Monday API returned errors: {data['errors']}")

    return data

if __name__ == "__main__":
    # Example usage (uncomment and replace with a real board ID to test)
    # try:
    #     board_data = fetch_board_items("YOUR_BOARD_ID")
    #     print(board_data)
    # except Exception as e:
    #     print(f"Error: {e}")
    pass