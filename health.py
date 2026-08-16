from aiohttp import web
import asyncio
import config

async def handle_health(request):
    # responds "OK" - used to check the server is alive
    return web.Response(text="OK", status=200)

async def run_health_server():
    app = web.Application() # creates the server app

    app.add_routes([web.get('/', handle_health)]) # registers a route for when someone sends a get request to the root url

    runner = web.AppRunner(app) # start/stop the web app
    await runner.setup()

    site = web.TCPSite(runner, '0.0.0.0',int(config.get_env("PORT"))) # listen on all interfaces on the port in env
    await site.start() # starts the server listening

    await asyncio.Event().wait() # keeps server running indefinitely
