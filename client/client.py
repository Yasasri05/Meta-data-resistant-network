import asyncio
import logging
import random
import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from aiocoap import Context, Message, Code

# Try to import protocol modules, but work without them if not available
try:
    from server.phases import ThreePhaseProtocol
    from core.obfuscation import TimingObfuscator, TrafficObfuscator
    PROTOCOL_AVAILABLE = True
except ImportError:
    PROTOCOL_AVAILABLE = False
    print("Note: Protocol modules not found. Using basic mode.")

logging.basicConfig(level=logging.WARNING)  # Reduce logging noise
logger = logging.getLogger("metadata-resistant-client")

class SimpleObfuscator:
    def __init__(self):
        self.min_delay = 0.1
        self.max_delay = 0.5
        
    async def apply_random_delay(self):
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)

class PrivacyEnhancedClient:
    def __init__(self, server_host='localhost', server_port=5683):
        self.server_host = server_host
        self.server_port = server_port
        self.context = None
        self.obfuscator = SimpleObfuscator()
        
        # Initialize 3-phase protocol if available
        if PROTOCOL_AVAILABLE:
            self.three_phase = ThreePhaseProtocol()
            self.timing_obfuscator = TimingObfuscator(base_delay=0.1, jitter_range=(0, 0.5))
            self.traffic_obfuscator = TrafficObfuscator()
            self.phase_completed = False
        else:
            self.three_phase = None
            self.phase_completed = True

    async def setup(self):
        try:
            self.context = await Context.create_client_context()
            return True
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            return False

    async def get_messages(self):
        try:
            await self.obfuscator.apply_random_delay()
            
            request = Message(
                code=Code.GET,
                uri=f'coap://{self.server_host}:{self.server_port}/messages'
            )
            
            response = await self.context.request(request).response
            
            if response.payload:
                return response.payload.decode('utf-8', errors='ignore')
            return None
            
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            return None

    async def send_message_basic(self, message):
        """Basic message sending (original method)"""
        try:
            await self.obfuscator.apply_random_delay()
            
            request = Message(
                code=Code.POST,
                uri=f'coap://{self.server_host}:{self.server_port}/messages',
                payload=message.encode('utf-8')
            )
            
            response = await self.context.request(request).response
            
            if response.payload:
                return response.payload.decode('utf-8', errors='ignore')
            return None
            
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return None

    async def send_message_phase(self, message):
        """Send message using 3-phase protocol (PDF compliant)"""
        if not PROTOCOL_AVAILABLE:
            return await self.send_message_basic(message)
        
        try:
            # PHASE 1: SETUP (First time only)
            if not self.phase_completed:
                print("\n🔐 PHASE 1: SETUP - Establishing secure session...")
                session_id = await self.three_phase.phase1_setup(
                    "client",
                    f"{self.server_host}:{self.server_port}"
                )
                print(f"   ✓ Session established: {session_id[:8]}...")
                self.phase_completed = True
            
            # PHASE 2: EXECUTION
            print("\n📤 PHASE 2: EXECUTION - Processing message...")
            
            # Execute protocol phase 2
            padded_message, dummy_packets = await self.three_phase.phase2_execution(
                message,
                self.traffic_obfuscator,
                self.timing_obfuscator
            )
            
            # Send real message
            request = Message(
                code=Code.POST,
                uri=f'coap://{self.server_host}:{self.server_port}/messages',
                payload=padded_message
            )
            response = await self.context.request(request).response
            
            # Send dummy packets if any
            for dummy in dummy_packets:
                dummy_request = Message(
                    code=Code.POST,
                    uri=f'coap://{self.server_host}:{self.server_port}/messages',
                    payload=dummy
                )
                await self.context.request(dummy_request).response
                print(f"   ✓ Dummy packet sent")
            
            # PHASE 3: VERIFICATION
            print("\n✅ PHASE 3: VERIFICATION - Verifying response...")
            verified_message = await self.three_phase.phase3_verification(response.payload)
            
            return verified_message if verified_message else "Message sent successfully"
            
        except Exception as e:
            print(f"   Phase protocol error: {e}")
            return await self.send_message_basic(message)

    async def run(self):
        print(f"\n🚀 Starting Metadata-Resistant Client")
        print(f"📍 Target: {self.server_host}:{self.server_port}")
        
        if not await self.setup():
            print("❌ Failed to initialize network context")
            return
        
        # Test connection
        print(f"\n🔌 Connecting to {self.server_host}:{self.server_port}...")
        
        try:
            test_response = await self.get_messages()
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            print(f"\nMake sure server is running at {self.server_host}:{self.server_port}")
            print(f"Try: python server/server.py in another terminal")
            return
        
        if test_response is None:
            print(f"\n❌ Could not connect to server")
            print(f"Make sure server is running at {self.server_host}:{self.server_port}")
            return
        
        print("\n" + "="*55)
        print("✅ CONNECTED TO METADATA-RESISTANT NETWORK")
        print("="*55)
        print(f"\n📨 Latest messages:\n{test_response}")
        
        print("\n📋 Commands:")
        print("   /exit      - Exit the client")
        print("   /refresh   - Refresh messages")
        print("   /phase     - Use 3-phase protocol (PDF compliant)")
        print("   /simple    - Use simple protocol")
        print("   /status    - Show privacy status")
        print("   <text>     - Send message to all users")
        print("-"*55)
        
        use_phase_protocol = PROTOCOL_AVAILABLE  # Use phase if available
        
        while True:
            try:
                message = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: input("\n💬 You: ")
                )
                
                if not message:
                    continue
                
                if message.lower() == '/exit':
                    # Print stats if available
                    if PROTOCOL_AVAILABLE and self.three_phase:
                        stats = self.three_phase.get_phase_statistics()
                        if stats:
                            print("\n📊 Protocol Statistics:")
                            print(f"   Setup phases: {stats.get('total_setup_phases', 0)}")
                            print(f"   Execution phases: {stats.get('total_execution_phases', 0)}")
                            print(f"   Verification phases: {stats.get('total_verification_phases', 0)}")
                            print(f"   Avg padding: {stats.get('avg_padding_overhead_bytes', 0):.0f} bytes")
                    print("\n👋 Goodbye!")
                    break
                    
                elif message.lower() == '/refresh':
                    messages = await self.get_messages()
                    if messages:
                        print(f"\n📨 Messages:\n{messages}")
                    else:
                        print("\n⚠️ Could not refresh messages")
                    continue
                    
                elif message.lower() == '/phase':
                    if PROTOCOL_AVAILABLE:
                        use_phase_protocol = True
                        print("✓ Using 3-phase protocol (PDF Section 5.3 compliant)")
                    else:
                        print("⚠️ Protocol modules not available. Using simple mode.")
                    continue
                    
                elif message.lower() == '/simple':
                    use_phase_protocol = False
                    print("✓ Using simple protocol")
                    continue
                    
                elif message.lower() == '/status':
                    print("\n🛡️ PRIVACY STATUS")
                    print("="*40)
                    print(f"✓ Connection: CoAP over UDP")
                    print(f"✓ Server: {self.server_host}:{self.server_port}")
                    print(f"✓ Timing Randomization: Active (0.1-0.5s delays)")
                    print(f"✓ Protocol Mode: {'3-Phase (PDF)' if use_phase_protocol else 'Simple'}")
                    if use_phase_protocol and PROTOCOL_AVAILABLE:
                        print(f"✓ Packet Padding: Active (512-byte normalization)")
                        print(f"✓ Dummy Traffic: Active")
                    print("="*40)
                    continue
                
                # Send message
                print("📤 Sending...")
                
                if use_phase_protocol:
                    response = await self.send_message_phase(message)
                else:
                    response = await self.send_message_basic(message)
                    
                if response:
                    print(f"✅ {response[:100]}")
                else:
                    print("❌ Failed to send message")
                    
                # Auto-refresh messages
                messages = await self.get_messages()
                if messages:
                    print(f"\n📨 Updated messages:\n{messages}")
                    
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                break
        
        if self.context:
            await self.context.shutdown()

async def main():
    parser = argparse.ArgumentParser(description='Metadata-Resistant CoAP Client')
    parser.add_argument('--host', default='localhost', help='Server IP address')
    parser.add_argument('--port', type=int, default=5683, help='Server port (default: 5683)')
    args = parser.parse_args()
    
    client = PrivacyEnhancedClient(args.host, args.port)
    await client.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Client stopped")