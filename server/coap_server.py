import asyncio
import logging
from aiocoap import Context, Message, Code, resource

logging.basicConfig(level=logging.INFO)

class SecureResource(resource.Resource):
    async def render_post(self, request):
        payload = request.payload.decode('utf-8')
        logging.info(f"Received secure message: {payload}")
        return Message(payload=b"Message received securely")

async def main():
    root = resource.Site()
    root.add_resource(['secure'], SecureResource())
    await Context.create_server_context(root, bind=('127.0.0.1', 5683))
    logging.info("CoAP Secure Server running on port 5683")
    await asyncio.get_running_loop().create_future()

if __name__ == "__main__":
    asyncio.run(main())