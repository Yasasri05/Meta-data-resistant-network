# Metadata-Resistant Communication Network

A secure and anonymous client-server communication system that resists metadata surveillance. This system leverages CoAP over DTLS, traffic obfuscation techniques, and optional routing over Tor/I2P to ensure minimal metadata leakage in resource-constrained environments.

## Overview

The goal of this project is to design and implement a **metadata-resistant** communication channel that enables secure, private, and anonymous data transmission between clients and a server. This is achieved using:

- **CoAP (Constrained Application Protocol)** for lightweight message exchange.
- **DTLS (Datagram Transport Layer Security)** for message confidentiality and integrity.
- **Traffic obfuscation** to prevent traffic pattern analysis.
- **Tor/I2P integration (optional)** for anonymized routing.

## Key Features

- CoAP Client-Server Architecture  
- DTLS Encryption Support  
- Metadata Protection Techniques  
- Anonymized Routing via Tor/I2P (Pluggable)  
- Client Listing and Message Retrieval  
- Interactive Messaging Interface

## Technologies Used

- Language: Python 3.x  
- CoAP Library: aiocoap  
- Security: DTLS (via tinydtls or OpenSSL wrapper)  
- Obfuscation: Randomized padding, timing delays  
- Anonymity Tools: Tor / I2P

## Setup Instructions

1. Clone the repository  
  ```bash
  git clone https://github.com/your-username/metadata-resistant-network.git
  cd metadata-resistant-network
```

2. Install dependencies  
  ```bash
  pip install -r requirements.txt
  ```

3. Start the server  
  ```bash
  python server/coap_server.py
````

4. Run the client  
  ```bash
  python client/coap_client.py
  ```

> NOTE: Make sure to configure your `dtls_config.json` and Tor/I2P settings if anonymity routing is enabled.

## How It Works

1. Clients initiate secure DTLS handshake with the CoAP server.  
2. Messages are sent with optional:  
   - Dummy traffic  
   - Timing delays  
   - Randomized payload sizes  
3. If enabled, communication is routed over Tor/I2P to mask source/destination IP addresses.  
4. Server processes and stores messages securely and returns acknowledgments.

## Current Capabilities

- CoAP over DTLS communication  
- Interactive messaging  
- Client list retrieval  
- Traffic obfuscation simulation  
- Modular routing layer for anonymity  
