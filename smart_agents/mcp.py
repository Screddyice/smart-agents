"""Read-only MCP adapter for the operational lessons API."""
import os
import httpx
from mcp.server.fastmcp import FastMCP


def validate_search(arguments):
    task = arguments.get('task')
    limit = arguments.get('limit', 5)
    if not isinstance(task, str) or not task.strip() or len(task) > 12000:
        raise ValueError('task must contain 1 to 12000 characters')
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError('limit must be an integer from 1 to 20')
    return task.strip(), limit


NO_LESSONS = 'No relevant lessons in the corpus for that task.'


def _valid_lesson(row):
    if not isinstance(row, dict):
        return False
    key = row.get('id')
    valid_id = type(key) is int or (isinstance(key, str) and bool(key.strip()))
    return valid_id and isinstance(row.get('lesson'), str) and bool(row['lesson'].strip())


def format_advice(body):
    if not isinstance(body, dict) or body.get('ok', True) is not True or body.get('error'):
        raise RuntimeError('Corpus search dependency unavailable')
    rows = body.get('advice')
    if not isinstance(rows, list) or not all(_valid_lesson(row) for row in rows):
        raise RuntimeError('Invalid Corpus search response')
    if not rows:
        return NO_LESSONS
    return '\n\n'.join(
        f"#{row['id']} [{row.get('category', 'lesson')} relevance {row.get('relevance', 0):.2f}]\n{row['lesson']}"
        for row in rows
    )


async def search(task, limit=5):
    task, limit = validate_search({'task': task, 'limit': limit})
    if os.environ.get('CORPUS_GATEWAY_URL'):
        from .gateway import search as gateway_search
        return await gateway_search(task, limit)
    base = os.environ.get('CORPUS_URL', 'http://127.0.0.1:8210').rstrip('/')
    headers = {}
    if token := os.environ.get('CORPUS_READ_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    async with httpx.AsyncClient(timeout=float(os.environ.get('CORPUS_TIMEOUT_S', '30'))) as client:
        response = await client.post(base + '/advise', json={'task': task, 'limit': limit}, headers=headers)
        response.raise_for_status()
    return format_advice(response.json())


def validate_recent(arguments):
    limit = arguments.get('limit', 10)
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError('limit must be an integer from 1 to 50')
    return limit


def format_recent(body):
    if body.get('ok') is False:
        raise RuntimeError('Corpus dependency unavailable')
    rows = body.get('lessons', [])
    if not rows:
        return 'No lessons in the corpus yet.'
    return '\n\n'.join(
        f"#{row['id']} [{row.get('category', 'lesson')} {row.get('occurred_at') or 'undated'}]\n{row['lesson']}"
        for row in rows
    )


async def recent(limit=10):
    limit = validate_recent({'limit': limit})
    base = os.environ.get('CORPUS_URL', 'http://127.0.0.1:8210').rstrip('/')
    headers = {}
    if token := os.environ.get('CORPUS_READ_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    async with httpx.AsyncClient(timeout=float(os.environ.get('CORPUS_TIMEOUT_S', '30'))) as client:
        response = await client.get(base + '/recent', params={'limit': limit}, headers=headers)
        response.raise_for_status()
    return format_recent(response.json())


server = FastMCP('smart-agents')


@server.tool(name='corpus_search', annotations={'readOnlyHint': True, 'destructiveHint': False})
async def corpus_search(task: str, limit: int = 5) -> str:
    """Retrieve lessons before unfamiliar/risky work or retrying failures. Cite applicable row IDs. Read-only."""
    validate_search({'task': task, 'limit': limit})
    try:
        return await search(task, limit)
    except httpx.HTTPStatusError as error:
        raise RuntimeError(f'Corpus search returned HTTP {error.response.status_code}') from None
    except httpx.TimeoutException:
        raise RuntimeError('Corpus search timed out') from None
    except Exception:
        # FastMCP includes exception messages in tool output. Never forward
        # endpoint URLs, malformed body text or local configuration errors.
        raise RuntimeError('Corpus search dependency unavailable') from None


# The default tool list stays exactly `corpus_search`, which installs and allow-rules rely on.
# A deployment that wants recency as well opts in with CORPUS_RECENT_TOOL=1.
if os.environ.get('CORPUS_RECENT_TOOL') == '1':
    @server.tool(name='corpus_recent', annotations={'readOnlyHint': True, 'destructiveHint': False})
    async def corpus_recent(limit: int = 10) -> str:
        """List the newest lessons by date, each with its date. Use corpus_search for lessons that fit a task. Read-only."""
        return await recent(limit)


def main():
    import logging
    from .userconfig import load
    # HTTPX logs the full endpoint and server-controlled reason at INFO.
    # Only change logging in the dedicated stdio process.
    logging.getLogger('httpx').setLevel(logging.WARNING)
    load()
    server.run(transport='stdio')


if __name__ == '__main__':
    main()
