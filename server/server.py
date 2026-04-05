import asyncio
import logging
import socket
import time
import sys
import random
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from aiocoap import resource, Context, Message, Code
import aiocoap

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("metadata-resistant-server")

class SimpleObfuscator:
    """Simplified obfuscation that works without complex dependencies"""
    
    def __init__(self):
        self.min_delay = 0.1
        self.max_delay = 0.5
        self.padding_probability = 0.3
        
    async def apply_random_delay(self):
        """Apply random delay for timing obfuscation"""
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)
    
    def add_padding(self, payload):
        """Add random padding to payload"""
        if random.random() < self.padding_probability:
            padding_size = random.randint(10, 50)
            padding = b'X' * padding_size
            return payload + padding
        return payload
    
    def remove_padding(self, payload):
        """Remove padding (simplified - just return original)"""
        while payload.endswith(b'X'):
            payload = payload[:-1]
        return payload
    
    def normalize_message_size(self, payload):
        """Normalize message size to a standard length"""
        target_size = 512  # Standard size
        if len(payload) < target_size:
            payload += b' ' * (target_size - len(payload))
        elif len(payload) > target_size:
            payload = payload[:target_size]
        return payload
    
    def denormalize_message_size(self, payload):
        """Remove normalization padding"""
        return payload.rstrip(b' ')
    
    def get_current_port_offset(self):
        return 0
    
    def get_next_frequency_hop(self):
        return None


class PrivacyEnhancedResource(resource.Resource):
    """Resource that handles messages with privacy features"""
    
    def __init__(self, obfuscator):
        super().__init__()
        self.messages = []
        self.clients = set()
        self.obfuscator = obfuscator

    def get_client_info(self, request):
        """Extract client information safely"""
        try:
            if hasattr(request, 'remote') and request.remote:
                if hasattr(request.remote, 'host'):
                    return request.remote.host
            return "unknown"
        except Exception:
            return "unknown"

    async def render_get(self, request):
        """Handle GET requests - retrieve messages"""
        try:
            # Apply random delay for timing obfuscation
            await self.obfuscator.apply_random_delay()
            
            client_info = self.get_client_info(request)
            masked_info = f"client-{hash(client_info) % 10000}"
            logger.info(f"GET request from: {masked_info}")
            
            # Create response payload
            if self.messages:
                # Show last 10 messages only
                recent_messages = self.messages[-10:]
                response_text = "=== Message History ===\n" + "\n".join(recent_messages)
            else:
                response_text = "=== Message History ===\nNo messages yet. Send a POST request to /messages"
            
            payload = response_text.encode()
            
            # Apply obfuscation
            payload = self.obfuscator.add_padding(payload)
            payload = self.obfuscator.normalize_message_size(payload)
            
            return Message(payload=payload)
            
        except Exception as e:
            logger.error(f"Error in GET handler: {e}")
            return Message(payload=f"Error: {str(e)}".encode())

    async def render_post(self, request):
        """Handle POST requests - receive messages"""
        try:
            # Apply random delay
            await self.obfuscator.apply_random_delay()
            
            # Get payload
            if request.payload:
                message_bytes = request.payload
                # Remove obfuscation
                message_bytes = self.obfuscator.remove_padding(message_bytes)
                message_bytes = self.obfuscator.denormalize_message_size(message_bytes)
                
                try:
                    message_text = message_bytes.decode('utf-8', errors='ignore')
                except:
                    message_text = str(message_bytes)
            else:
                message_text = "(empty message)"
            
            client_info = self.get_client_info(request)
            timestamp = time.strftime("%H:%M:%S")
            client_display = f"User-{hash(client_info) % 1000}"
            
            formatted_message = f"[{timestamp}] {client_display}: {message_text}"
            self.messages.append(formatted_message)
            
            # Keep only last 100 messages
            if len(self.messages) > 100:
                self.messages = self.messages[-100:]
            
            logger.info(f"Message from {client_display}: {message_text[:50]}")
            
            # Create response
            response_text = f"Message received: {message_text[:100]}"
            payload = response_text.encode()
            payload = self.obfuscator.add_padding(payload)
            
            return Message(payload=payload)
            
        except Exception as e:
            logger.error(f"Error in POST handler: {e}")
            return Message(payload=f"Error: {str(e)}".encode())


async def main():
    """Main server function"""
    try:
        logger.info("Starting Metadata-Resistant CoAP Server...")
        
        # Initialize obfuscator
        obfuscator = SimpleObfuscator()
        
        # Create resource tree
        root = resource.Site()
        message_resource = PrivacyEnhancedResource(obfuscator)
        root.add_resource(['messages'], message_resource)
        root.add_resource([''], message_resource)  # Default route
        
        # Get local IP - FIXED: Use actual IP instead of 0.0.0.0
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            local_ip = "127.0.0.1"
        
        # FIXED: Bind to specific IP, not 0.0.0.0 (Windows doesn't support any-address well)
        bind_addr = (local_ip, 5683)
        
        logger.info(f"🚀 Server starting on {local_ip}:5683")
        logger.info(f"📡 Binding to: {local_ip}:5683")
        
        # Create server context
        server_context = await Context.create_server_context(root, bind=bind_addr)
        
        print("\n" + "="*50)
        print(f"✅ METADATA-RESISTANT SERVER RUNNING")
        print(f"📡 IP Address: {local_ip}")
        print(f"🔌 Port: 5683")
        print(f"🔗 Connect with: python client_fixed.py --host {local_ip}")
        print("="*50 + "\n")
        
        # Keep server running
        await asyncio.Future()
        
    except Exception as e:
        logger.error(f"Server error: {e}")
        print(f"\n❌ Server failed to start: {e}")
        print("\nTroubleshooting:")
        print("1. Run PowerShell as Administrator")
        print("2. Check if port 5683 is in use: netstat -an | findstr 5683")
        print("3. Try a different port by changing 5683 to 5684 or 5685")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
        logger.info("Server shutdown")