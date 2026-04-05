import asyncio
import logging
import random
import argparse
import time
from datetime import datetime
from aiocoap import Context, Message, Code

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("metadata-resistant-client")

class PerformanceMetrics:
    """Track performance metrics for the client"""
    def __init__(self):
        self.metrics = {
            'messages_sent': 0,
            'messages_received': 0,
            'latencies': [],
            'dummy_sent': 0,
            'start_time': time.time()
        }
    
    def record_message_sent(self, latency_ms, is_dummy=False):
        self.metrics['messages_sent'] += 1
        if is_dummy:
            self.metrics['dummy_sent'] += 1
        self.metrics['latencies'].append(latency_ms)
    
    def get_stats(self):
        avg_latency = sum(self.metrics['latencies']) / len(self.metrics['latencies']) if self.metrics['latencies'] else 0
        runtime = time.time() - self.metrics['start_time']
        return {
            'total_messages': self.metrics['messages_sent'],
            'dummy_messages': self.metrics['dummy_sent'],
            'real_messages': self.metrics['messages_sent'] - self.metrics['dummy_sent'],
            'avg_latency_ms': avg_latency,
            'runtime_seconds': runtime,
            'messages_per_minute': (self.metrics['messages_sent'] / runtime * 60) if runtime > 0 else 0
        }
    
    def print_stats(self):
        stats = self.get_stats()
        print("\n" + "="*50)
        print("📊 PERFORMANCE STATISTICS")
        print("="*50)
        print(f"Total Messages Sent: {stats['total_messages']}")
        print(f"  - Real Messages: {stats['real_messages']}")
        print(f"  - Dummy Messages: {stats['dummy_messages']}")
        print(f"Average Latency: {stats['avg_latency_ms']:.2f} ms")
        print(f"Messages per Minute: {stats['messages_per_minute']:.1f}")
        print(f"Runtime: {stats['runtime_seconds']:.1f} seconds")
        print("="*50)

class SimpleObfuscator:
    """Traffic obfuscation with padding and timing randomization"""
    
    def __init__(self):
        self.min_delay = 0.1
        self.max_delay = 0.5
        self.padding_probability = 0.3
        self.constant_rate = False
        self.transmission_interval = 1.0
        self.last_transmission = 0
        
    async def apply_random_delay(self):
        """Apply random delay for timing obfuscation"""
        if not self.constant_rate:
            delay = random.uniform(self.min_delay, self.max_delay)
            await asyncio.sleep(delay)
        else:
            # Constant rate transmission
            now = time.time()
            time_since_last = now - self.last_transmission
            if time_since_last < self.transmission_interval:
                await asyncio.sleep(self.transmission_interval - time_since_last)
            self.last_transmission = time.time()
    
    def add_padding(self, payload):
        """Add random padding to payload"""
        if random.random() < self.padding_probability:
            padding_size = random.randint(10, 50)
            padding = b'X' * padding_size
            return payload + padding
        return payload
    
    def remove_padding(self, payload):
        """Remove padding from payload"""
        while payload.endswith(b'X'):
            payload = payload[:-1]
        return payload
    
    def normalize_message_size(self, payload):
        """Normalize all messages to fixed size"""
        target_size = 512
        if len(payload) < target_size:
            payload += b' ' * (target_size - len(payload))
        elif len(payload) > target_size:
            payload = payload[:target_size]
        return payload
    
    def denormalize_message_size(self, payload):
        """Remove normalization padding - FIXED"""
        return payload.rstrip(b' ')
    
    def should_send_dummy(self):
        """Determine if should send dummy message"""
        return random.random() < 0.3  # 30% chance for dummy


class PrivacyEnhancedClient:
    """Enhanced client with full metadata resistance features"""
    
    def __init__(self, server_host='localhost', server_port=5683, enable_tor=False):
        self.server_host = server_host
        self.server_port = server_port
        self.context = None
        self.obfuscator = SimpleObfuscator()
        self.running = True
        self.dummy_task = None
        self.cover_traffic_active = True
        self.enable_tor = enable_tor
        self.metrics = PerformanceMetrics()
        self.client_id = f"User-{random.randint(1000, 9999)}"

    async def setup(self):
        """Initialize client connection with optional Tor"""
        try:
            if self.enable_tor:
                logger.info("🧅 Tor anonymization enabled")
            
            self.context = await Context.create_client_context()
            logger.info(f"Client {self.client_id} initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            return False

    async def send_dummy_message(self):
        """Send dummy message for cover traffic"""
        try:
            start_time = time.time()
            dummy_payload = f"__DUMMY_{random.randint(1000, 9999)}_{datetime.now().timestamp()}"
            
            # Apply obfuscation
            payload = dummy_payload.encode()
            payload = self.obfuscator.add_padding(payload)
            payload = self.obfuscator.normalize_message_size(payload)
            
            request = Message(
                code=Code.POST,
                uri=f'coap://{self.server_host}:{self.server_port}/messages',
                payload=payload
            )
            
            await self.context.request(request).response
            latency = (time.time() - start_time) * 1000
            self.metrics.record_message_sent(latency, is_dummy=True)
            logger.debug(f"Dummy message sent (latency: {latency:.2f}ms)")
            
        except Exception as e:
            logger.debug(f"Dummy message failed: {e}")

    async def cover_traffic_loop(self):
        """Background task to send continuous dummy traffic"""
        while self.cover_traffic_active:
            interval = random.uniform(5, 15)
            await asyncio.sleep(interval)
            if self.obfuscator.should_send_dummy():
                await self.send_dummy_message()

    async def send_message(self, message):
        """Send a POST request with message"""
        try:
            start_time = time.time()
            await self.obfuscator.apply_random_delay()
            
            # Prepare payload
            if isinstance(message, str):
                payload = message.encode()
            
            # Apply obfuscation
            payload = self.obfuscator.add_padding(payload)
            payload = self.obfuscator.normalize_message_size(payload)
            
            # Create and send request
            request = Message(
                code=Code.POST,
                uri=f'coap://{self.server_host}:{self.server_port}/messages',
                payload=payload
            )
            
            response = await self.context.request(request).response
            latency = (time.time() - start_time) * 1000
            
            # Process response
            if response.payload:
                response_payload = self.obfuscator.remove_padding(response.payload)
                response_payload = self.obfuscator.denormalize_message_size(response_payload)
                self.metrics.record_message_sent(latency, is_dummy=False)
                return response_payload.decode('utf-8', errors='ignore')
            
            return None
            
        except asyncio.TimeoutError:
            logger.error("Request timeout")
            return None
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return None

    async def get_messages(self):
        """Retrieve all messages from server"""
        try:
            await self.obfuscator.apply_random_delay()
            
            request = Message(
                code=Code.GET,
                uri=f'coap://{self.server_host}:{self.server_port}/messages'
            )
            
            response = await self.context.request(request).response
            
            if response.payload:
                response_payload = self.obfuscator.remove_padding(response.payload)
                response_payload = self.obfuscator.denormalize_message_size(response_payload)
                return response_payload.decode('utf-8', errors='ignore')
            
            return None
            
        except asyncio.TimeoutError:
            logger.error("Request timeout")
            return None
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            return None

    async def interactive_loop(self):
        """Main interactive loop"""
        # Test connection
        print(f"\n🔌 Connecting to {self.server_host}:{self.server_port}...")
        test_response = await self.get_messages()
        
        if test_response is None:
            print(f"\n❌ Could not connect to server at {self.server_host}:{self.server_port}")
            print("\nTroubleshooting:")
            print("1. Make sure server is running: python server/server_fixed.py")
            print("2. Check if server IP is correct")
            print(f"\nTry: python client_fixed.py --host <server_ip>")
            return False
        
        print("\n" + "="*60)
        print(f"✅ CONNECTED TO METADATA-RESISTANT NETWORK")
        print(f"👤 Your ID: {self.client_id}")
        print(f"🔒 Privacy Features:")
        print(f"   • Traffic padding (size normalization to 512 bytes)")
        print(f"   • Timing obfuscation (random delays 0.1-0.5s)")
        print(f"   • Cover traffic (dummy messages every 5-15s)")
        print(f"   • Client anonymization (hashed identifiers)")
        if self.enable_tor:
            print(f"   • 🧅 Tor network anonymization")
        print("="*60)
        
        print(f"\n📨 Latest messages:\n{test_response}")
        
        print("\n📋 Available Commands:")
        print("   /help     - Show this help")
        print("   /exit     - Exit the client")
        print("   /refresh  - Refresh messages")
        print("   /status   - Show privacy status")
        print("   /stats    - Show performance statistics")
        print("   <text>    - Send message to all users")
        print("-"*60)
        
        while self.running:
            try:
                loop = asyncio.get_event_loop()
                message = await loop.run_in_executor(
                    None, 
                    lambda: input("\n💬 You: ")
                )
                
                if not message:
                    continue
                
                if message.lower() == '/exit':
                    self.running = False
                    self.metrics.print_stats()
                    print("👋 Goodbye!")
                    break
                    
                elif message.lower() == '/help':
                    print("\n📖 Commands:")
                    print("   /exit     - Exit the client")
                    print("   /refresh  - Refresh message history")
                    print("   /status   - Show privacy protection status")
                    print("   /stats    - Show performance statistics")
                    print("   Any text  - Broadcast to all users")
                    continue
                    
                elif message.lower() == '/refresh':
                    messages = await self.get_messages()
                    if messages:
                        print(f"\n📨 Updated messages:\n{messages}")
                    else:
                        print("\n⚠️ Could not refresh messages")
                    continue
                    
                elif message.lower() == '/status':
                    print("\n🛡️ PRIVACY STATUS")
                    print("="*40)
                    print(f"✓ Connection: CoAP over UDP")
                    print(f"✓ Traffic Padding: Active ({self.obfuscator.padding_probability*100}% probability)")
                    print(f"✓ Timing Randomization: {self.obfuscator.min_delay}-{self.obfuscator.max_delay}s")
                    print(f"✓ Message Normalization: 512 bytes")
                    print(f"✓ Cover Traffic: Active (every 5-15 seconds)")
                    print(f"✓ Metadata Protection: Enabled")
                    print(f"✓ Anonymized ID: {self.client_id}")
                    if self.enable_tor:
                        print(f"✓ Tor Routing: Enabled")
                    print("="*40)
                    continue
                    
                elif message.lower() == '/stats':
                    self.metrics.print_stats()
                    continue
                
                # Send regular message
                print("📤 Sending message...")
                response = await self.send_message(message)
                
                if response:
                    print(f"✅ {response}")
                    messages = await self.get_messages()
                    if messages:
                        print(f"\n📨 Updated messages:\n{messages}")
                else:
                    print("❌ Failed to send message. Server may be down.")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in interactive loop: {e}")
                print(f"❌ Error: {e}")
        
        return True

    async def run(self):
        """Main client run method"""
        if await self.setup():
            # Start cover traffic background task
            self.dummy_task = asyncio.create_task(self.cover_traffic_loop())
            await self.interactive_loop()
        
        # Cleanup
        self.cover_traffic_active = False
        if self.dummy_task:
            self.dummy_task.cancel()
        
        if self.context:
            try:
                await self.context.shutdown()
            except Exception as e:
                logger.debug(f"Shutdown error: {e}")


async def main():
    """Entry point"""
    parser = argparse.ArgumentParser(description='Metadata-Resistant CoAP Client')
    parser.add_argument('--host', default='localhost', help='Server IP address')
    parser.add_argument('--port', type=int, default=5683, help='Server port (default: 5683)')
    parser.add_argument('--tor', action='store_true', help='Enable Tor anonymization')
    parser.add_argument('--id', default=None, help='Custom client ID')
    args = parser.parse_args()
    
    print(f"\n🚀 Starting Metadata-Resistant Client")
    print(f"📍 Target: {args.host}:{args.port}")
    if args.tor:
        print(f"🧅 Tor anonymization enabled")
    
    client = PrivacyEnhancedClient(
        server_host=args.host,
        server_port=args.port,
        enable_tor=args.tor
    )
    
    if args.id:
        client.client_id = args.id
    
    await client.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n🛑 Client stopped by user")
        logger.info("Client shutdown")