<h1 align="center">Hyperion PQC</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Beta-red.svg" alt="Status Beta">
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg" alt="License GPL-3.0">
  <img src="https://img.shields.io/badge/Crypto-Kyber--512%20%7C%20ML--KEM-orange" alt="Crypto Kyber-512">
  <img src="https://img.shields.io/badge/Network-Tor%20Onion%20Routing-purple" alt="Tor Network">
  <img src="https://img.shields.io/badge/Python-3.9+-blue" alt="Python Version">
</p>

<p align="center">
  <strong>Post-Quantum Encrypted Messenger — Built for the Open Internet</strong>
</p>

---

> "Privacy is not about having something to hide. It's about having something to protect."

## 📌 What is This?

**Hyperion** is a peer-to-peer encrypted messenger built around one idea: *your conversations belong to you, and only you.* It uses **post-quantum cryptography** — the kind that stays secure even against future quantum computers — combined with **onion routing via Tor** to give you a private channel that's both technically strong and philosophically honest.

This project started as a research effort into digital anonymity and freedom of expression on the open internet. It's not a consumer product. It's a proof of concept, a learning tool, and an open invitation to anyone who cares about where private communication is heading. 

Everything here is open source under **GPL-3.0**. You can read it, run it, audit it, fork it, break it, and improve it.

## ⚖️ Why Does This Exist?

The internet promised open communication. What we got instead is platforms that log everything, governments that can compel disclosure, and infrastructure built on cryptography that quantum computers will eventually break. 

This project is a small answer to that problem. Not the only answer, and not a perfect one — but an honest one. The cryptographic primitives used here (`Kyber-512`, `Ed25519`, `AES-256-GCM`, `Double Ratchet`) are the same building blocks that serious security researchers use. The goal is to make them accessible, auditable, and free.

---

## 🚀 Features

* **Kyber-512 Post-Quantum Key Exchange:** The core of the handshake. Kyber (now standardized as *ML-KEM* by NIST in FIPS 203) is designed to resist attacks from both classical and quantum computers. This means conversations started today stay private even if a sufficiently powerful quantum computer exists in 10 years and someone recorded your traffic.
* **Double Ratchet with Perfect Forward Secrecy:** Every single message uses a different encryption key. Even if an attacker somehow got the key for message 47, they can't decrypt message 46 or message 48. Signal uses the same approach. Each key is derived, used once, then discarded.
* **Ed25519 Identity Verification:** Gives each user a persistent cryptographic identity. You can verify that the person you're talking to today is the same person you talked to yesterday by comparing fingerprints — a short 16-character string derived from their public key.
* **Tor Hidden Service:** Routes your connection through the Tor network so neither party knows the other's IP address. When Tor is available, the server side gets a `.onion` address that can be shared directly.
* **Encrypted Identity Storage:** Your private key never sits on disk in plaintext. It's protected with Scrypt (a memory-hard key derivation function) and AES-256-GCM. Even if someone gets your `hyperion_identity.json` file, they can't read your key without your password.
* **Encrypted File Transfer:** Supports sending arbitrary files through the same encrypted channel, chunked and reassembled in order on the receiving end.

---

## 🛠️ Cryptographic Stack

Understanding what's protecting you matters. Here's the full stack and why each piece was chosen:

| Primitive / Protocol | Role | Details & Context |
| :--- | :--- | :--- |
| **CRYSTALS-Kyber (Kyber-512)** | Key Encapsulation (KEM) | Based on Module Learning With Errors (MLWE). Standardized as **FIPS 203**. Implemented via `liboqs`. |
| **HKDF-SHA3-256** | Key Derivation | Extracts and expands raw KEM output into a high-entropy root key for the Double Ratchet (RFC 5869). |
| **Double Ratchet** | Symmetric Key Management | Inspired by Signal Protocol. Hashes chain keys forward with SHA3-256 after every message to prevent backward reconstruction. |
| **AES-256-GCM** | Authenticated Encryption | Provides confidentiality and integrity. The authentication tag is verified *before* decryption to prevent tampering. |
| **Ed25519** | Identity Signatures | Signs the handshake payload to prevent Man-in-the-Middle (MitM) attacks. Fast, compact, and trusted. |
| **Scrypt** | Password Hashing (At Rest) | Memory-hard key derivation function to resist GPU/ASIC brute-force attacks (`N=2^14, r=8, p=1`). |

---

## 📥 Installation

You'll need **Python 3.9** or later. 

The tricky dependency is `liboqs-python`, which wraps the C library from the *Open Quantum Safe* project. It has a native component, so a simple pip install is usually enough on most platforms but may require a C compiler on some systems.

```bash
# Clone the repository
git clone [https://github.com/yourusername/hyperion-pqc.git](https://github.com/yourusername/hyperion-pqc.git)
cd hyperion-pqc

# Install dependencies
pip install -r requirements.txt

```
> 💡 **Note:** If liboqs-python fails to install, check the OQS Python documentation for platform-specific instructions. On Ubuntu/Debian you may need build-essential and cmake first.
> 
### Tor Setup (Optional)
For Tor support, install Tor separately and run it with the control port enabled:
```bash
# Example for Linux
tor --ControlPort 9051

```
*Tor Browser also works — it runs a local SOCKS5 proxy on port 9150 with a control port on 9151.*
## 💻 How to Use (Step-by-Step)
Using Hyperion is straightforward. Here is a step-by-step walkthrough from the perspective of two users: **Alice (hosting the node)** and **Bob (connecting to the peer)**.
### 1. Initial Preparation (One-Time Setup)
Before starting, both Alice and Bob must ensure all dependencies are installed and then launch the application:
```bash
python main.py

```
 * **Set Password:** On the very first run, both users will be prompted to set a new password. This password locks and protects your cryptographic *identity key* on your local disk. **Do not forget it**, as it will be required every time the app opens—there is no password recovery mechanism by design.
 * **Get Fingerprint:** Once inside, each user receives a unique 16-character string called a **Fingerprint**, which permanently represents their cryptographic identity.
### 2. Establishing the Connection: Alice & Bob
 * **Alice's Steps:** Alice clicks the **"Host Node"** button. The application automatically generates Kyber-512 keys and attempts to instantiate a local *Tor hidden service*.
   * If Tor is active, Alice will get a unique .onion address.
   * If Tor is unavailable, Alice will get a local IP address (e.g., 192.168.1.5:9999).
   * This address is automatically copied to her *clipboard*. Alice shares it with Bob using any preferred communication medium (WhatsApp, Signal, Email, etc.). **Note:** Sharing this address over open networks is entirely safe; it only tells Bob where to connect and does not compromise the security of the actual chat.
 * **Bob's Steps:** Upon receiving the address from Alice, Bob clicks **"Connect Peer"**, pastes the address, and presses **Enter**.
 * **Automatic Handshake:** Within seconds, a PQC-powered handshake executes in the background: exchanging Kyber keys, verifying Ed25519 identity signatures, and initializing the Double Ratchet. When successful, the interface status will change to **"SECURE CHANNEL ESTABLISHED"**.
### 3. Identity Verification (Crucial Step!)
This is the most critical part of the process and is often ignored. To ensure that an adversary isn't intercepting the communication channel (**Man-in-the-Middle Attack**), follow this verification process immediately after connecting:
 1. Type the /fingerprint command in the chat bar.
 2. The app will display your own fingerprint alongside your peer's fingerprint.
 3. Perform **Out-of-Band Verification**: Compare these strings using a completely different communication channel (e.g., a voice call, or reading it out loud in person). If Alice reads her fingerprint and it perfectly matches what Bob sees on his screen for his peer, the session is 100% secure and authentic. (This functions exactly like the "Safety Number" system in Signal or WhatsApp).
### 4. During the Active Chat Session
Once the secure channel is active, it behaves like a standard messaging layout:
 * **Send Messages & Files:** Type text and press Enter to send encrypted messages. To send a file, click the **"Send File"** button and select the document from the dialog box.
 * **Continuous Key Rotation:** Every single message sent uses a brand new encryption key derived through the *Double Ratchet* mechanism—completely automated in the background.
 * **Manual Rekeying:** If your chat session goes on for a long time and you want an extra layer of structural separation, type /rekey to rotate the root keys manually.
 * **Panic Button:** If an emergency arises and you need to clear your footprint instantly, press the **"Panic"** button in the UI or use the Ctrl+Shift+X shortcut. The app will immediately wipe all active cryptographic keys and conversation logs from the RAM, terminating the process automatically within 3 seconds.
## 🛑 Important Limitations
Before expecting a commercial user experience like WhatsApp or Signal, please review these specific research-oriented design boundaries:
 * **Single Connection Only:** The system only supports 1-on-1 direct peer connections. Simultaneous multi-peer chats or group infrastructures are not supported.
 * **Non-Persistent Connections:** Sessional integrity is temporary. If either user closes the application, the session is completely terminated. Because this is a pure peer-to-peer (P2P) architecture with no central servers, chat history is never queued or saved externally. Reconnecting requires running a brand-new handshake from scratch.
## 🛡️ Threat Model
Hyperion is honest about what it does and does not protect against.
### What is Protected:
 * **Passive Network Surveillance:** Adversaries capturing raw network packets cannot read the encrypted contents.
 * **IP Address Correlation:** Passing data through Tor hidden circuits masks the true IP addresses of both hosts from each other and outsiders.
 * **Future Quantum Attacks:** Intercepted session data remains secure against retro-active quantum decryption due to the underlying Kyber-512 architecture.
 * **Past Session Compromise:** *Perfect Forward Secrecy* prevents an adversary from decrypting past logged chats even if current sessional keys are leaked later.
### What is NOT Protected:
 * **Endpoint Compromise:** An operating system or kernel that has already been infected with an active infostealer or malware payload.
 * **Advanced Metadata Analysis:** High-level timing analysis, message frequency mapping, and connection duration modeling.
 * **Unverified Fingerprints:** Skipping manual fingerprint verification leaves the session open to active Man-in-the-Middle key-swapping schemes.
 * **Memory Forensics:** Python does not natively guarantee immediate *RAM scrubbing*. The panic button makes a best-effort attempt to clear runtime arrays, but artifacts might still be retrievable via forensic hardware extraction immediately after termination.
> ⚠️ **Tor Caveat:** Global adversaries capable of observing both ends of a Tor circuit can potentially map traffic profiles using timing correlations. For nation-state level threats, software alone is never a standalone solution.
> 
## 🚨 Disclaimer & Project Status
> ⚠️ **CRITICAL:** The Hyperion project is currently in its **Beta Phase** and is strictly meant for research and educational purposes. The codebase **has not been audited by an independent, professional third-party firm**.
> 
Cryptographic engineering is highly fragile—the minor misconfiguration of an implementation vector can break theoretical safety. Do not rely on this project as your primary means of defense if your life, safety, or high-risk operational security depends on it. If you are in a vulnerable situation, utilize battle-tested tools and consult trusted frameworks like the EFF's Surveillance Self-Defense Guide.
### 🐛 Bug Reporting & Feedback
We actively look for code reviews, feedback, and structural critiques from peer developers and security researchers to refine the implementation. If you catch a bug, structural glitch, or a technical flaw:
 * **Functional/UI Bugs:** Please open a new *Issue* in this repository outlining the detailed steps to reproduce, environmental logs, and error traces so we can isolate the bug.
 * **Cryptographic Vulnerabilities:** If you discover a theoretical flaw or implementation issue regarding the math/crypto layers, please initiate an open discussion thread within the *Issues* tab first so it can be publicly vetted before submitting a *Pull Request*.
## 🤝 Contributing
Contributions are highly welcome. High-priority improvement paths currently include:
 * Completing a full *Diffie-Hellman ratchet* implementation to allow post-compromise break-in recovery.
 * Migrating data packets from basic string delimiters (||END||) to a structured *binary framing protocol*.
 * Porting core application structures to mobile ecosystems (Android/iOS).
## 📚 References & Further Reading
These resources serve as the architectural foundation for Hyperion:
 * NIST FIPS 203 — ML-KEM Standard : Official NIST standardization parameters for CRYSTALS-Kyber.
 * Open Quantum Safe (OQS) Project : Main repository and ecosystem for the underlying liboqs bindings.
 * The Signal Protocol Specifications : The foundational reference documentation for the *Double Ratchet* algorithm.
 * RFC 5869 — HKDF Specification : Standard specifications for HMAC-based Extract-and-Expand Key Derivation Functions.
 * The Tor Project Documentation : Technical setup and rules regarding *Onion Hidden Services*.
 * A Graduate Course in Applied Cryptography : A comprehensive free textbook by Dan Boneh & Victor Shoup detailing cryptographic primitives.
## 📝 License
Distributed under the **GNU General Public License v3.0**. See LICENSE for the full text. You can copy, modify, and distribute this software, provided you keep it open-source under the same license.
```

```