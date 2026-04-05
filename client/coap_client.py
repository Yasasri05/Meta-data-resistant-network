import asyncio
import logging
from aiocoap import Context, Message, Code

logging.basicConfig(level=logging.INFO)

async def main():
    context = await Context.create_client_context()
    
    while True:
        message = input("\nEnter message (or 'quit' to exit): ")
        if message.lower() == 'quit':
            break
            
        request = Message(code=Code.POST, payload=message.encode('utf-8'), uri='coap://127.0.0.1/secure')
        
        try:
            response = await context.request(request).response
            print(f"Response: {response.payload.decode('utf-8')}")
        except Exception as e:
            print(f"Failed to send message: {e}")

if __name__ == "__main__":
    asyncio.run(main())