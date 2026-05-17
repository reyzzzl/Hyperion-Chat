Hyperion PQC
Post-Quantum Encrypted Messenger — Built for the Open Internet
"Privacy is not about having something to hide. It's about having something to protect."
What is This?
Hyperion is a peer-to-peer encrypted messenger built around one idea: your conversations belong to you, and only you. It uses post-quantum cryptography — the kind that stays secure even against future quantum computers — combined with onion routing via Tor to give you a private channel that's both technically strong and philosophically honest.
This project started as a research effort into digital anonymity and freedom of expression on the open internet. It's not a consumer product. It's a proof of concept, a learning tool, and an open invitation to anyone who cares about where private communication is heading.
Everything here is open source under GPL-3.0. You can read it, run it, audit it, fork it, break it, and improve it.
Why Does This Exist?
The internet promised open communication. What we got instead is platforms that log everything, governments that can compel disclosure, and infrastructure built on cryptography that quantum computers will eventually break.
This project is a small answer to that problem. Not the only answer, and not a perfect one — but an honest one. The cryptographic primitives used here (Kyber-512, Ed25519, AES-256-GCM, Double Ratchet) are the same building blocks that serious security researchers use. The goal is to make them accessible, auditable, and free.
Features
Kyber-512 Post-Quantum Key Exchange is the core of the handshake. Kyber (now standardized as ML-KEM by NIST in FIPS 203) is designed to resist attacks from both classical and quantum computers. This means conversations started today stay private even if a sufficiently powerful quantum computer exists in 10 years and someone recorded your traffic.
Double Ratchet with Perfect Forward Secrecy means every single message uses a different encryption key. Even if an attacker somehow got the key for message 47, they can't decrypt message 46 or message 48. Signal uses the same approach. Each key is derived, used once, then discarded.
Ed25519 Identity Verification gives each user a persistent cryptographic identity. You can verify that the person you're talking to today is the same person you talked to yesterday by comparing fingerprints — a short 16-character string derived from their public key.
Tor Hidden Service routes your connection through the Tor network so neither party knows the other's IP address. When Tor is available, the server side gets a .onion address that can be shared directly.
Encrypted Identity Storage means your private key never sits on disk in plaintext. It's protected with Scrypt (a memory-hard key derivation function) and AES-256-GCM. Even if someone gets your hyperion_identity.json file, they can't read your key without your password.
Encrypted File Transfer supports sending arbitrary files through the same encrypted channel, chunked and reassembled in order on the receiving end.
Cryptographic Stack
Understanding what's protecting you matters. Here's the full stack and why each piece was chosen.
CRYSTALS-Kyber / ML-KEM (Kyber-512) handles key encapsulation — the process of two parties agreeing on a shared secret without ever sending that secret over the wire. Kyber is based on the hardness of the Module Learning With Errors (MLWE) problem, which has no known efficient quantum algorithm. NIST standardized it in August 2024 as FIPS 203. Implementation via liboqs.
HKDF-SHA3-256 is used to mix the raw Kyber output into a proper root key before handing it to the Double Ratchet. Raw KEM output shouldn't be used directly as a symmetric key — HKDF (RFC 5869) extracts and expands it into something with the right entropy distribution.
Double Ratchet (inspired by the Signal Protocol) manages the chain of message keys. Each chain key is hashed forward with SHA3-256 after every message, so old keys can't be reconstructed from new ones. This is the symmetric ratchet — not the full Diffie-Hellman ratchet from Signal, which would require ephemeral DH on every message and is left as a future improvement.
AES-256-GCM encrypts every message. GCM provides both confidentiality (nobody reads the message) and authentication (nobody tampers with the message). The tag is verified before decryption, so any modification is caught immediately.
Ed25519 is used for identity signatures. Every handshake includes a signature over the Kyber public key + identity public key, so you know the handshake wasn't hijacked mid-stream. Ed25519 is fast, small, and widely trusted.
Scrypt protects the identity key at rest. Scrypt is deliberately memory-hard, meaning brute-force attacks require large amounts of RAM — not just CPU time. Parameters: N=2^14, r=8, p=1.
Installation
You'll need Python 3.9 or later. The tricky dependency is liboqs-python, which wraps the C library from the Open Quantum Safe project. It has a native component, so a simple pip install is usually enough on most platforms but may require a C compiler on some systems.
Start by cloning the repo and installing dependencies:
Bash
If liboqs-python fails to install, check the OQS Python documentation for platform-specific instructions. On Ubuntu/Debian you may need build-essential and cmake first.
For Tor support, install Tor separately and run it with control port enabled:
Bash
Tor Browser also works — it runs a local SOCKS5 proxy on port 9150 with control port on 9151.
Usage
Run the application:
Bash
On first run, you'll be asked to set a password for your identity key. This password protects your Ed25519 private key on disk. Don't lose it — there's no recovery mechanism by design.
To host a node: click "Host Node". Hyperion will generate Kyber-512 keys, attempt to create a Tor hidden service, and display your .onion address (or local IP if Tor isn't available). Share this address with the person you want to talk to.
To connect: click "Connect Peer" and paste the address you received. The PQC handshake happens automatically — Kyber key exchange, identity verification, Double Ratchet initialization. The whole thing takes under a second on a local connection.
In-chat commands:
/fingerprint shows your identity fingerprint and your peer's fingerprint. Compare these out-of-band (voice call, in person) to verify you're not talking to an impersonator.
/rekey manually rotates the ratchet root key. Useful if you want an extra layer of separation between conversation sessions.
/quit closes the connection and exits.
Ctrl+Shift+X triggers the panic button — wipes the shared secret and ratchet keys from memory, clears chat history, closes the connection, and exits after 3 seconds. Use this if you need to terminate quickly and leave no session state behind.
Threat Model
Hyperion is honest about what it does and doesn't protect against. Understanding the threat model is essential for using any security tool correctly.
What Hyperion protects against: passive network surveillance (someone recording your traffic can't read it), IP address correlation when using Tor (neither party learns the other's real IP), future quantum attacks on recorded traffic (Kyber-512 is quantum-resistant), and key compromise of past sessions (Perfect Forward Secrecy means old messages stay encrypted even if today's keys are later compromised).
What Hyperion does not protect against: an adversary who has already compromised your device at the OS level, metadata analysis beyond IP addresses (timing, message frequency, connection duration), identity verification without an out-of-band channel to compare fingerprints, and memory forensics after a session (Python doesn't guarantee secure memory wiping — the panic button makes a best-effort attempt but this is not cryptographically guaranteed).
Tor caveats: Tor provides strong anonymity but isn't magic. Global adversaries capable of observing both ends of the Tor circuit can potentially correlate timing. For most threat models, Tor is more than sufficient. For nation-state adversaries, additional operational security measures are necessary that go beyond what any software can provide.
Limitations and Known Issues
This is research software. It has not been audited by a third party. The Double Ratchet implementation here is a symmetric-only ratchet — it doesn't include the Diffie-Hellman ratchet that Signal uses for break-in recovery. This means if an attacker gets your current chain key, they can decrypt future messages until the next manual /rekey. A full Signal-style ratchet is a planned improvement.
The protocol uses a simple delimiter-based framing (||END||) rather than a proper length-prefixed binary protocol. This is functional but less robust than a production implementation.
Only one connection at a time is supported. Multi-peer support would require significant architectural changes.
Contributing
Pull requests are welcome. If you find a cryptographic issue, please open an issue rather than a PR — security bugs deserve a discussion before a fix is merged publicly.
Areas where contributions would be most valuable: a full DH ratchet for break-in recovery, a proper binary framing protocol, mobile port, and a third-party cryptographic audit.
References and Further Reading
The cryptography here didn't come from nowhere. If you want to understand it properly, these are the primary sources:
NIST FIPS 203 — ML-KEM Standard — the official Kyber standardization document
Open Quantum Safe Project — the liboqs library and broader PQC ecosystem
The Signal Protocol — the original Double Ratchet specification
RFC 5869 — HKDF — the key derivation function used throughout
Tor Project — onion routing and the hidden service protocol
A Graduate Course in Applied Cryptography — Boneh & Shoup, free textbook covering most of the primitives used here
An Intensive Introduction to Cryptography — Boaz Barak, another excellent free resource
License
GNU General Public License v3.0. See LICENSE for the full text.
This means: you can use, study, modify, and distribute this software freely. If you distribute a modified version, you must also make the source code available under the same license. You cannot incorporate this into proprietary software without making that software open source too.
Disclaimer
This software is provided for educational and research purposes. The authors make no guarantees about its security for any particular use case. Cryptographic software is hard to get right — use it thoughtfully, understand its limitations, and don't rely on it as your only line of defense.
If you're in a situation where your safety depends on communication security, please also consult established resources like the EFF's Surveillance Self-Defense guide.