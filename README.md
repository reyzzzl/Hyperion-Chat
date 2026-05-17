<h1 align="center">Hyperion PQC</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Beta-red.svg" alt="Status Beta">
  <img src="https://img.shields.io/badge/UI-CustomTkinter-blue.svg" alt="UI CustomTkinter">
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

* **Modern CustomTkinter GUI:** A dark-themed graphical interface with real-time connection status, integrated secure text inputs, interactive modal dialogs, and a dedicated live System Log.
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

### 1. Install System Dependencies
The critical dependency is `liboqs-python`, which wraps the native C library from the *Open Quantum Safe* project. Depending on your platform, you may need a build environment:

* **Ubuntu/Debian:**
  ```bash
  sudo apt install build-essential cmake tor

```
### 2. Clone and Install Python Packages
```bash
# Clone the repository
git clone [https://github.com/yourusername/hyperion-pqc.git](https://github.com/yourusername/hyperion-pqc.git)
cd hyperion-pqc

# Install required modules
pip install -r requirements.txt

```
### 3. Tor Configuration (Optional for Onion Mode)
For Tor support, ensure Tor is running locally on your machine with the control port enabled:
```bash
tor --ControlPort 9051

```
*Tor Browser also works natively — it opens a local SOCKS5 proxy on port 9150 with a control port on 9151, which Hyperion will attempt to find automatically.*
## 💻 How to Use (Step-by-Step GUI Guide)
Hyperion operates entirely via a graphical user interface. Follow these steps to initialize identities, set up nodes, and establish secure links.
### 1. Initial Preparation & Identity Unlock
Launch the application from the terminal window:
```bash
python hyperion_pqc_final.py

```
 * **First Run (Create Identity):** A modal dialog window will appear asking to set a local vault password. Confirm the password to initialize and save the identity profile.
 * **Subsequent Runs (Unlock Identity):** A security prompt will request the configuration password. The application grants a maximum of **3 entry attempts** before enforcing a hard exit lock due to safety tolerances.
 * Once successfully unlocked, the unique 16-character cryptographic **Fingerprint ID** appears visible on the top right boundary of the chat header.
### 2. Establishing the Connection: Hosting vs Connecting
 * **Steps for the Host Node:**
   1. Click the **"Host Node"** button on the left navigation column.
   2. The window options freeze inputs, set the main terminal indicator status to STARTING..., generate ephemeral key components, and hook up a *Tor hidden service*.
   3. If an active Tor loop is located, a .onion string address generates. If a Tor loop is missing, the application defaults to local infrastructure mode and provisions a local network bind string (e.g., 192.168.1.5:9999).
   4. The network string **automatically copies to the operating system clipboard** and logs to the interactive green *System Log* viewer panel. Share this connectivity metadata string with the targeted connection peer.
 * **Steps for the Connecting Peer:**
   1. Click the **"Connect Peer"** option button on the left menu pane.
   2. An address entry popup box renders on the display layout. Paste the connection metadata string provided by the hosting node and confirm by clicking **"Connect"** or hitting **Enter**.
 * **Handshake Completion:** The framework processes the socket data streams asynchronously. The interface initializes post-quantum calculations, maps the identity blocks, verifies structural integrity, and locks the state channels. The main dashboard area prints SECURE CHANNEL ESTABLISHED upon successful link generation.
### 3. Identity Verification (Mandatory Audit)
To structurally guarantee that an unauthorized network agent is not running a traffic proxy attack configuration (**Man-in-the-Middle Attack**), run this immediate operational check:
 1. Focus cursor placement into the main text box field at the bottom section, type /fingerprint, and press **Enter**.
 2. The main screen output log surfaces the local fingerprint properties alongside the received identity hash block of the connected peer.
 3. Contrast and cross-check these exact character positions with the remote operator through an isolated **Out-of-Band Channel** (e.g., an encrypted voice call, or direct physical reading). If both independent views match accurately, the data pipeline is validated.
### 4. Interactive UI Controls
 * **Messaging:** Type your text sequence into the bottom layout bar input zone and execute with **Enter**. Keys cycle automatically for every discrete message interaction.
 * **Binary File Delivery:** Select the **"Send File"** option widget. Choose a document target via the native system directory manager. The engine maps the raw files into discrete 512KB chunks, pushes them down the ratcheted pipeline, and displays step progress metrics on the receiving screen terminal. Completed transfers append to the system user Downloads directory using the file structure moniker hyperion_.
 * **Manual Sessional Rekeying:** Execute a /rekey input entry string inside the central terminal text block line to instantly trigger an administrative rotation step across the root key array.
 * **Emergency Memory Evacuation:** If system compromise occurs, select the red structural **"Panic"** button on the dashboard or invoke the Ctrl+Shift+X keyboard sequence macro. The application memory arrays instantly perform a cryptographic scrub, wipe text widgets, kill running socket threads, write diagnostic status updates to the local console viewport, and shut down the active operating system thread window context cleanly within 3 seconds.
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

* [NIST FIPS 203 — ML-KEM Standard](https://csrc.nist.gov/pubs/fips/203/ipd)
* [Open Quantum Safe (OQS) Project](https://openquantumsafe.org/)
* [The Signal Protocol Specifications](https://signal.org/docs/)
* [RFC 5869 — HKDF Specification](https://datatracker.ietf.org/doc/html/rfc5869)
* [The Tor Project Documentation](https://community.torproject.org/onion-services/)
* [A Graduate Course in Applied Cryptography](https://toc.cryptobook.us/)
## 📝 License
Distributed under the **GNU General Public License v3.0**. See LICENSE for the full text. You can copy, modify, and distribute this software, provided you keep it open-source under the same license.
```