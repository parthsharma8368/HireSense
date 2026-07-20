import httpx

_client: httpx.AsyncClient = None

def get_http_client() -> httpx.AsyncClient:
    """
    Get or create the global shared httpx.AsyncClient.
    """
    global _client
    if _client is None or _client.is_closed:
        # Configure connection pool limits for production scalability
        limits = httpx.Limits(max_keepalive_connections=50, max_connections=100)
        _client = httpx.AsyncClient(limits=limits, timeout=30.0)
    return _client

async def close_http_client():
    """
    Close the global shared httpx.AsyncClient.
    """
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
        _client = None
