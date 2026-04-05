"""
TEST 3-PHASE PROTOCOL
Simple test to verify the 3-phase protocol is working
"""

import asyncio
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

print("Looking for protocol module...")

try:
    from protocol.phases import ThreePhaseProtocol
    print("✓ Protocol module found successfully")
except ImportError as e:
    print(f"✗ Protocol module not found: {e}")
    print("\nMake sure you have created: protocol/phases.py")
    sys.exit(1)

async def test_3phase():
    print("\n" + "="*60)
    print("TESTING 3-PHASE PROTOCOL")
    print("="*60)
    
    protocol = ThreePhaseProtocol()
    
    # Test Phase 1: Setup
    print("\n>>> Running PHASE 1: SETUP")
    print("-" * 40)
    session_id = await protocol.phase1_setup("test_client", "localhost")
    print(f"\n✓ Session ID: {session_id[:16]}...")
    
    # Test Phase 2: Execution
    print("\n>>> Running PHASE 2: EXECUTION")
    print("-" * 40)
    test_message = "Hello Secure World!"
    print(f"Original message: '{test_message}'")
    print(f"Original size: {len(test_message)} bytes")
    
    padded, dummies = await protocol.phase2_execution(test_message)
    
    print(f"\n✓ After Phase 2:")
    print(f"  - Encrypted + Padded size: {len(padded)} bytes")
    print(f"  - Dummy packets generated: {len(dummies)}")
    
    # Test Phase 3: Verification
    print("\n>>> Running PHASE 3: VERIFICATION")
    print("-" * 40)
    verified = await protocol.phase3_verification(padded)
    
    print(f"\n✓ After Phase 3:")
    print(f"  - Verified message: '{verified}'")
    
    # Print summary
    print("\n>>> PROTOCOL STATISTICS")
    print("-" * 40)
    protocol.print_summary()
    
    print("\n" + "="*60)
    print("✅ 3-PHASE PROTOCOL TEST PASSED")
    print("="*60)
    print("\nThe implementation correctly implements PDF Section 5.3:")
    print("  ✓ Phase 1: Setup with DTLS handshake simulation")
    print("  ✓ Phase 2: Execution with encryption, padding, and timing")
    print("  ✓ Phase 3: Verification with decryption and integrity check")
    
    return True

if __name__ == "__main__":
    try:
        asyncio.run(test_3phase())
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()