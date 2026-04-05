import asyncio
import logging
import socket
import time
import random
from datetime import datetime
from aiocoap import resource, Context, Message, Code

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("metadata-resistant-server")

class PerformanceMetrics:
    """Track server performance metrics"""
    def __init__(self):
        self.metrics = {
            'total_requests': 0,
            'get_requests': 0,
            'post_requests': 0,
            'dummy_messages': 0,
            'real_messages': 0,
            'latencies': [],
            'packet_sizes': [],
            'start_time': time.time()
        }
    
    def record_request(self, req_type, latency_ms, packet_size):
        self.metrics['total_requests'] += 1
        if req_type == 'GET':
            self.metrics['get_requests'] += 1
        else:
            self.metrics['post_requests'] += 1
        self.metrics['latencies'].append(latency_ms)
        self.metrics['packet_sizes'].append(packet_size)
    
    def record_message(self, is_dummy):
        if is_dummy:
            self.metrics['dummy_messages'] += 1
        else:
            self.metrics['real_messages'] += 1
    
    def get_stats(self):
        avg_latency = sum(self.metrics['latencies']) / len(self.metrics['latencies']) if self.metrics['latencies'] else 0
        avg_packet = sum(self.metrics['packet_sizes']) / len(self.metrics['packet_sizes']) if self.metrics['packet_sizes'] else 0
        runtime = time.time() - self.metrics['start_time']
        return {
            'total_requests': self.metrics['total_requests'],
            'get_requests': self.metrics['get_requests'],
            'post_requests': self.metrics['post_requests'],
            'dummy_messages': self.metrics['dummy_messages'],
            'real_messages': self.metrics['real_messages'],
            'avg_latency_ms': avg_latency,
            'avg_packet_size_bytes': avg_packet,
            'runtime_seconds': runtime,
            'requests_per_minute': (self.metrics['total_requests'] / runtime * 60) if runtime > 0 else 0
        }

class SimpleObfuscator:
    """Server-side obfuscation"""
    
    def __init__(self):
        self.min_delay = 0.1
        self.max_delay = 0.5
        self.padding_probability = 0.3
        
    async def apply_random_delay(self):
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)
    
    def add_padding(self, payload):
        if random.random() < self.padding_probability:
            padding_size = random.randint(10, 50)
            padding = b'X' * padding_size
            return payload + padding
        return payload
    
    def remove_padding(self, payload):
        while payload.endswith(b'X'):
            payload = payload[:-1]
        return payload
    
    def normalize_message_size(self, payload):
        target_size = 512
        if len(payload) < target_size:
            payload += b' ' * (target_size - len(payload))
        elif len(payload) > target_size:
            payload = payload[:target_size]
        return payload
    
    def denormalize_message_size(self, payload):
        """Remove normalization padding - FIXED"""
        return payload.rstrip(b' ')
    
    def is_dummy_message(self, message_text):
        """Detect dummy messages"""
        return message_text.startswith('__DUMMY_') or 'DUMMY' in message_text


class PrivacyEnhancedResource(resource.Resource):
    """Resource that handles messages with privacy features"""
    
    def __init__(self, obfuscator):
        super().__init__()
        self.messages = []
        self.clients = set()
        self.obfuscator = obfuscator
        self.metrics = PerformanceMetrics()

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
        start_time = time.time()
        try:
            await self.obfuscator.apply_random_delay()
            
            client_info = self.get_client_info(request)
            masked_info = f"client-{hash(client_info) % 10000}"
            logger.info(f"GET request from: {masked_info}")
            
            # Create response payload
            if self.messages:
                recent_messages = self.messages[-10:]
                response_text = "=== Message History ===\n" + "\n".join(recent_messages)
            else:
                response_text = "=== Message History ===\nNo messages yet. Send a POST request to /messages"
            
            payload = response_text.encode()
            payload = self.obfuscator.add_padding(payload)
            payload = self.obfuscator.normalize_message_size(payload)
            
            latency = (time.time() - start_time) * 1000
            self.metrics.record_request('GET', latency, len(payload))
            
            return Message(payload=payload)
            
        except Exception as e:
            logger.error(f"Error in GET handler: {e}")
            return Message(payload=f"Error: {str(e)}".encode())

    async def render_post(self, request):
        """Handle POST requests - receive messages"""
        start_time = time.time()
        try:
            await self.obfuscator.apply_random_delay()
            
            # Get payload
            if request.payload:
                message_bytes = request.payload
                message_bytes = self.obfuscator.remove_padding(message_bytes)
                message_bytes = self.obfuscator.denormalize_message_size(message_bytes)
                
                try:
                    message_text = message_bytes.decode('utf-8', errors='ignore')
                except:
                    message_text = str(message_bytes)
            else:
                message_text = "(empty message)"
            
            # Clean up the message text (remove extra spaces from normalization)
            message_text = message_text.strip()
            
            # Check if dummy message
            is_dummy = self.obfuscator.is_dummy_message(message_text)
            
            client_info = self.get_client_info(request)
            timestamp = time.strftime("%H:%M:%S")
            client_display = f"User-{hash(client_info) % 1000}"
            
            # Only store real messages (non-dummy and not empty)
            if not is_dummy and message_text and message_text != "(empty message)":
                formatted_message = f"[{timestamp}] {client_display}: {message_text}"
                self.messages.append(formatted_message)
                logger.info(f"Message from {client_display}: {message_text[:50]}")
            elif is_dummy:
                logger.debug(f"Dummy message received from {client_display}")
            
            # Keep only last 100 messages
            if len(self.messages) > 100:
                self.messages = self.messages[-100:]
            
            # Record metrics
            latency = (time.time() - start_time) * 1000
            self.metrics.record_request('POST', latency, len(request.payload) if request.payload else 0)
            self.metrics.record_message(is_dummy)
            
            # Create response
            if is_dummy:
                response_text = f"✓ Dummy acknowledged"
            else:
                response_text = f"✓ Message received"
            
            payload = response_text.encode()
            payload = self.obfuscator.add_padding(payload)
            
            return Message(payload=payload)
            
        except Exception as e:
            logger.error(f"Error in POST handler: {e}")
            return Message(payload=f"Error: {str(e)}".encode())


async def print_stats_periodically(metrics):
    """Print server statistics every 30 seconds"""
    while True:
        await asyncio.sleep(30)
        stats = metrics.get_stats()
        print("\n" + "="*50)
        print("📊 SERVER PERFORMANCE STATISTICS")
        print("="*50)
        print(f"Total Requests: {stats['total_requests']}")
        print(f"  - GET: {stats['get_requests']}")
        print(f"  - POST: {stats['post_requests']}")
        print(f"Messages Processed: {stats['real_messages'] + stats['dummy_messages']}")
        print(f"  - Real: {stats['real_messages']}")
        print(f"  - Dummy: {stats['dummy_messages']}")
        print(f"Average Latency: {stats['avg_latency_ms']:.2f} ms")
        print(f"Average Packet Size: {stats['avg_packet_size_bytes']:.0f} bytes")
        print(f"Requests per Minute: {stats['requests_per_minute']:.1f}")
        print(f"Runtime: {stats['runtime_seconds']:.0f} seconds")
        print("="*50)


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
        root.add_resource([''], message_resource)
        
        # Get local IP
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            local_ip = "127.0.0.1"
        
        bind_addr = (local_ip, 5683)
        
        # Create server context
        server_context = await Context.create_server_context(root, bind=bind_addr)
        
        # Start stats printer
        asyncio.create_task(print_stats_periodically(message_resource.metrics))
        
        print("\n" + "="*50)
        print(f"✅ METADATA-RESISTANT SERVER RUNNING")
        print(f"📡 IP Address: {local_ip}")
        print(f"🔌 Port: 5683")
        print(f"🔒 Privacy Features Active:")
        print(f"   • Packet Padding (512-byte normalization)")
        print(f"   • Timing Randomization (0.1-0.5s delays)")
        print(f"   • Dummy Message Detection")
        print(f"   • Performance Monitoring")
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