# Hyperion PQC

<p align="center">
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
## 💻 Usage
Run the application:
```bash
python main.py

```
 1. **First Run:** You'll be asked to set a password for your identity key. This password protects your Ed25519 private key on disk. **Don't lose it** — there's no recovery mechanism by design.
 2. **Hosting a Node:** Click **"Host Node"**. Hyperion will generate Kyber-512 keys, attempt to create a Tor hidden service, and display your .onion address (or local IP if Tor isn't available). Share this address with your peer.
 3. **Connecting:** Click **"Connect Peer"** and paste the address you received. The PQC handshake happens automatically.
### ⌨️ In-Chat Commands
 * /fingerprint : Shows your identity fingerprint and your peer's fingerprint. Compare these out-of-band (voice call, in person) to verify your peer.
 * /rekey : Manually rotates the ratchet root key for an extra layer of session separation.
 * /quit : Closes the connection and exits safely.
 * Ctrl+Shift+X *(Panic Button)* : Wipes the shared secret and ratchet keys from memory, clears chat history, closes the connection, and exits after 3 seconds.
## 🛡️ Threat Model
Hyperion is honest about what it does and doesn't protect against.
### What Hyperion Protects Against:
 * **Passive Network Surveillance:** Someone recording your traffic cannot read it.
 * **IP Address Correlation:** Neither party learns the other's real IP address when routing through Tor.
 * **Future Quantum Attacks:** Intercepted and recorded traffic remains secure against future quantum decryption via Kyber-512.
 * **Past Session Compromise:** Perfect Forward Secrecy ensures old messages stay encrypted even if today's keys are leaked.
### What Hyperion Does NOT Protect Against:
 * **Endpoint Compromise:** An adversary who has already compromised your device at the OS/kernel level.
 * **Advanced Metadata Analysis:** Timing analysis, message frequency, and connection duration patterns.
 * **Unverified Fingerprints:** If you don't check fingerprints out-of-band, you are vulnerable to active MitM during the initial setup.
 * **Memory Forensics:** Python doesn't guarantee secure memory scrubbing. The panic button makes a best-effort attempt, but state remnants might exist in RAM.
> ⚠️ **Tor Caveat:** Global adversaries capable of observing both ends of the Tor circuit can potentially correlate traffic timing. For nation-state threats, software alone is never a complete solution.
> 
## 🛑 Limitations & Known Issues
 * **Symmetric-Only Ratchet:** The current Double Ratchet implementation does not include the Diffie-Hellman ratchet component for break-in recovery. If an attacker compromises a chain key, they can decrypt future messages until a manual /rekey is triggered.
 * **Framing Protocol:** Uses simple delimiter-based framing (||END||) instead of a length-prefixed binary protocol.
 * **Single Connection:** Only supports 1-on-1 direct connections. Multi-peer architecture is not implemented.
 * **Non-Audited:** This is research software and has **not** been audited by a professional third party.
## 🤝 Contributing
Pull requests are welcome. **If you find a cryptographic flaw, please open an issue describing the theory rather than a direct PR** — security bugs deserve an open discussion before a fix is merged publicly.
**High-priority areas:**
 * Implementing the full DH ratchet layer.
 * Migrating to a proper binary framing protocol.
 * Mobile platform porting.
 * Third-party cryptographic auditing.
## 📚 References & Further Reading
 * NIST FIPS 203 — ML-KEM Standard
 * Open Quantum Safe Project
 * The Signal Protocol Specs
 * RFC 5869 — HKDF Specification
 * The Tor Project Documentation
 * *A Graduate Course in Applied Cryptography* — Boneh & Shoup
 * *An Intensive Introduction to Cryptography* — Boaz Barak
## 📝 License
Distributed under the **GNU General Public License v3.0**. See LICENSE for the full text. You can copy, modify, and distribute this software, provided you keep it open-source under the same license.
## 🚨 Disclaimer
This software is provided strictly for educational and research purposes. Cryptographic engineering is notoriously easy to break and hard to get right. Do not rely on this project as your sole line of defense in life-or-death situations. If your safety depends on secure communications, utilize seasoned platforms and consult resources like the **EFF's Surveillance Self-Defense Guide**.
```

```