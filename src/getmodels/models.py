"""Model fetching service for OpenAI-compatible endpoints."""

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ModelFetchError(Exception):
    """Raised when model fetching fails."""
    pass


class ModelFetcher:
    """Fetches models from OpenAI-compatible API endpoints."""

    def __init__(self, endpoint_url: str, api_key: str, timeout: int = 30):
        """Initialize the fetcher.
        
        Args:
            endpoint_url: Full URL to the models endpoint (e.g., https://api.example.com/v1/models).
            api_key: API key for authentication.
            timeout: Request timeout in seconds.
        """
        self.endpoint_url = endpoint_url
        self.api_key = api_key
        self.timeout = timeout

    def fetch_models(self) -> list[dict[str, Any]]:
        """Fetch models from the endpoint.
        
        Returns:
            List of model dictionaries from the API response.
            
        Raises:
            ModelFetchError: If the request fails or response is invalid.
        """
        try:
            request = Request(
                self.endpoint_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "getmodels/0.1.0",
                },
            )
            
            with urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            
            if not isinstance(data, dict):
                raise ModelFetchError("Invalid response format: expected JSON object")
            
            models = data.get("data", [])
            if not isinstance(models, list):
                raise ModelFetchError("Invalid response format: 'data' field must be a list")
            
            return models
            
        except HTTPError as e:
            raise ModelFetchError(f"HTTP error {e.code}: {e.reason}") from e
        except URLError as e:
            raise ModelFetchError(f"Connection error: {e.reason}") from e
        except json.JSONDecodeError as e:
            raise ModelFetchError(f"Invalid JSON response: {e}") from e
        except Exception as e:
            raise ModelFetchError(f"Unexpected error: {e}") from e

    def transform_to_opencode_format(self, models: list[dict[str, Any]]) -> dict[str, Any]:
        """Transform OpenAI models response to OpenCode config format.
        
        Args:
            models: List of model dictionaries from OpenAI-compatible API.
            
        Returns:
            Dictionary in OpenCode format: {model_id: model_config}.
        """
        opencode_models = {}
        
        for model in models:
            model_id = model.get("id")
            if not model_id:
                continue
            
            model_config = {
                "name": model_id,
            }
            
            opencode_models[model_id] = model_config
        
        return opencode_models
