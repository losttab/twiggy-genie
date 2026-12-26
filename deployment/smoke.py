"""Read-only public staging checks. Supply only an authorized test user's bearer."""
import argparse
import asyncio
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def verify(origin, token):
    async with httpx.AsyncClient(base_url=origin, timeout=30, follow_redirects=False) as client:
        assert (await client.get('/health')).json() == {'status': 'ok'}
        assert (await client.get('/api/profile')).status_code == 401
        assert (await client.post('/mcp', json={})).status_code == 401
        client.headers['Authorization'] = 'Bearer ' + token
        assert (await client.get('/api/profile')).status_code == 200
        async with streamable_http_client(origin + '/mcp', http_client=client) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                tools = {tool.name for tool in (await session.list_tools()).tools}
                assert tools == {'search_restaurants','get_menu','add_to_cart','view_cart',
                                 'preview_order','place_order','track_order','cancel_order'}
                result = await session.call_tool('search_restaurants', {'filters': {'availability': 'open'}})
                assert not result.isError
                data = result.structuredContent
                if data['restaurants']:
                    menu = await session.call_tool('get_menu', {'restaurantId': data['restaurants'][0]['id']})
                    assert not menu.isError
                cart = await session.call_tool('view_cart', {})
                assert not cart.isError
    print('Read-only staging HTTP, authentication, discovery and MCP checks passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin')
    args = parser.parse_args()
    token = os.getenv('TWIGGY_SMOKE_TOKEN')
    if not token or not args.origin.startswith('https://'):
        parser.error('HTTPS origin and TWIGGY_SMOKE_TOKEN are required')
    try:
        asyncio.run(verify(args.origin.rstrip('/'), token))
    except Exception as error:
        print('Staging check failed:', type(error).__name__)
        raise SystemExit(1) from None
