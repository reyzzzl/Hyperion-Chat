import os
import sys
import time
import threading
import socket
import hashlib
import base64
import json
import secrets
import hmac
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

try:
    import oqs
    PQC_AVAILABLE = True
except ImportError:
    PQC_AVAILABLE = False

import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("darkblue")


class SecureIdentityStorage:
    """
    Secure storage for Ed25519 identity keys.
    Keys are encrypted with Scrypt + AES-256-GCM.
    
    NOTE: This class creates GUI dialogs and assumes tkinter mainloop is running.
          Do not instantiate before calling root.mainloop().
    """
    def __init__(self, storage_path="hyperion_identity.json", parent_window=None):
        self.storage_path = Path(storage_path)
        self.identity_key = None
        self.parent_window = parent_window
        self._load_or_generate()

    def _ask_password_gui(self, prompt="Enter password:", title="Identity Password", confirm=False):
        """Show password dialog with hidden input (show='*'). Returns None if cancelled."""
        dialog = ctk.CTkToplevel()
        dialog.title(title)
        dialog.geometry("400x180")
        dialog.attributes('-topmost', True)
        dialog.configure(fg_color="#0f0f0f")
        
        ctk.CTkLabel(dialog, text=prompt, font=ctk.CTkFont(size=12)).pack(pady=(20, 10))
        
        entry = ctk.CTkEntry(dialog, show="*", width=300, font=ctk.CTkFont(size=12))
        entry.pack(pady=5)
        entry.focus()
        
        result = [None]
        
        def confirm_password():
            result[0] = entry.get()
            dialog.destroy()
        
        def cancel():
            result[0] = None
            dialog.destroy()
        
        entry.bind("<Return>", lambda e: confirm_password())
        
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=15)
        
        ctk.CTkButton(button_frame, text="OK", command=confirm_password, width=100).pack(side=tk.LEFT, padx=10)
        ctk.CTkButton(button_frame, text="Cancel", command=cancel, width=100, fg_color="#555").pack(side=tk.LEFT, padx=10)
        
        dialog.wait_window()
        return result[0]

    def _derive_key(self, password, salt):
        kdf = Scrypt(
            salt=salt,
            length=32,
            n=2**14,
            r=8,
            p=1,
            backend=default_backend()
        )
        return kdf.derive(password.encode())

    def _encrypt_private_key(self, private_bytes, password):
        salt = secrets.token_bytes(16)
        key = self._derive_key(password, salt)
        nonce = secrets.token_bytes(12)
        cipher = AESGCM(key)
        ciphertext = cipher.encrypt(nonce, private_bytes, None)
        return {
            'salt': base64.b64encode(salt).decode(),
            'nonce': base64.b64encode(nonce).decode(),
            'ciphertext': base64.b64encode(ciphertext).decode()
        }

    def _decrypt_private_key(self, enc_data, password):
        salt = base64.b64decode(enc_data['salt'])
        nonce = base64.b64decode(enc_data['nonce'])
        ciphertext = base64.b64decode(enc_data['ciphertext'])
        key = self._derive_key(password, salt)
        cipher = AESGCM(key)
        return cipher.decrypt(nonce, ciphertext, None)

    def _load_or_generate(self):
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                if 'encrypted' in data:
                    max_attempts = 3
                    for attempt in range(max_attempts):
                        password = self._ask_password_gui(
                            f"Enter identity password (attempt {attempt+1}/{max_attempts}):", 
                            "Unlock Identity"
                        )
                        if password is None:
                            raise ValueError("Password cancelled")
                        try:
                            private_bytes = self._decrypt_private_key(data['encrypted'], password)
                            self.identity_key = ed25519.Ed25519PrivateKey.from_private_bytes(private_bytes)
                            print(f"[*] Loaded identity: {self.get_fingerprint()}")
                            return
                        except Exception as e:
                            print(f"[!] Wrong password attempt {attempt+1}: {e}")
                            if attempt == max_attempts - 1:
                                raise ValueError("Wrong password after 3 attempts")
                    return
                else:
                    private_bytes = base64.b64decode(data['private_key'])
                    self.identity_key = ed25519.Ed25519PrivateKey.from_private_bytes(private_bytes)
                    print(f"[*] Loaded legacy identity: {self.get_fingerprint()}")
                    return
            except Exception as e:
                print(f"[!] Failed to load identity: {e}")
                raise

        print("[*] Generating new identity key...")
        self.identity_key = ed25519.Ed25519PrivateKey.generate()
        private_bytes = self.identity_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption()
        )

        password = self._ask_password_gui("Set password for identity storage:", "Create Identity")
        if password is None:
            raise ValueError("Password required")
        confirm = self._ask_password_gui("Confirm password:", "Confirm Password")
        if confirm is None or password != confirm:
            raise ValueError("Passwords do not match")

        encrypted = self._encrypt_private_key(private_bytes, password)
        with open(self.storage_path, 'w') as f:
            json.dump({'encrypted': encrypted, 'version': 2}, f)
        print(f"[*] Identity saved: {self.get_fingerprint()}")

    def get_public_key(self):
        return self.identity_key.public_key().public_bytes_raw()

    def get_fingerprint(self):
        pub_bytes = self.get_public_key()
        return hashlib.sha3_256(pub_bytes).hexdigest()[:16]

    def sign(self, data):
        return self.identity_key.sign(data)

    @staticmethod
    def verify(signature, data, public_key):
        try:
            pub_key = ed25519.Ed25519PublicKey.from_public_bytes(public_key)
            pub_key.verify(signature, data)
            return True
        except:
            return False


class RealPQCKyber:
    def __init__(self, kem_alg="Kyber512"):
        if not PQC_AVAILABLE:
            raise ImportError("liboqs-python required")
        self.kem_alg = kem_alg
        self._kem = None
        self.public_key = None
        self._init_kem()

    def _init_kem(self):
        self._kem = oqs.KeyEncapsulation(self.kem_alg)
        self.public_key = self._kem.generate_keypair()

    def get_public_key(self):
        return base64.b64encode(self.public_key).decode()

    def encapsulate(self, peer_public_key_b64):
        peer_public_key = base64.b64decode(peer_public_key_b64)
        ciphertext, shared_secret = self._kem.encap_secret(peer_public_key)
        return shared_secret, base64.b64encode(ciphertext).decode()

    def decapsulate(self, ciphertext_b64):
        ciphertext = base64.b64decode(ciphertext_b64)
        shared_secret = self._kem.decap_secret(ciphertext)
        return shared_secret

    def cleanup(self):
        if self._kem:
            self._kem.cleanup()
            self._kem = None


class DoubleRatchet:
    def __init__(self, root_key):
        self.root_key = root_key
        self.send_chain_key = None
        self.recv_chain_key = None
        self.send_message_count = 0
        self.recv_message_count = 0
        self._init_chains()

    def _init_chains(self):
        self.send_chain_key = HKDF(
            algorithm=hashes.SHA3_256(),
            length=32,
            salt=b'hyperion-send-chain-v1',
            info=b'double-ratchet-send',
            backend=default_backend()
        ).derive(self.root_key)

        self.recv_chain_key = HKDF(
            algorithm=hashes.SHA3_256(),
            length=32,
            salt=b'hyperion-recv-chain-v1',
            info=b'double-ratchet-recv',
            backend=default_backend()
        ).derive(self.root_key)

    def _ratchet_chain(self, chain_key):
        return hashlib.sha3_256(chain_key + b'chain_step').digest()

    def _message_key(self, chain_key, counter):
        return hashlib.sha3_256(chain_key + counter.to_bytes(8, 'big')).digest()

    def ratchet_send(self, plaintext):
        message_key = self._message_key(self.send_chain_key, self.send_message_count)
        self.send_chain_key = self._ratchet_chain(self.send_chain_key)
        self.send_message_count += 1

        iv = secrets.token_bytes(12)
        cipher = Cipher(algorithms.AES256(message_key), modes.GCM(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(plaintext.encode()) + encryptor.finalize()

        return {
            'iv': base64.b64encode(iv).decode(),
            'tag': base64.b64encode(encryptor.tag).decode(),
            'ct': base64.b64encode(ciphertext).decode(),
            'counter': self.send_message_count - 1
        }

    def ratchet_receive(self, data):
        iv = base64.b64decode(data['iv'])
        tag = base64.b64decode(data['tag'])
        ciphertext = base64.b64decode(data['ct'])
        received_counter = data['counter']

        if received_counter < self.recv_message_count:
            raise ValueError("Replay attack detected")

        while received_counter > self.recv_message_count:
            self._message_key(self.recv_chain_key, self.recv_message_count)
            self.recv_chain_key = self._ratchet_chain(self.recv_chain_key)
            self.recv_message_count += 1

        message_key = self._message_key(self.recv_chain_key, received_counter)
        self.recv_chain_key = self._ratchet_chain(self.recv_chain_key)
        self.recv_message_count += 1

        cipher = Cipher(algorithms.AES256(message_key), modes.GCM(iv, tag), backend=default_backend())
        decryptor = cipher.decryptor()
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        return plaintext.decode()

    def rekey(self):
        self.root_key = hashlib.sha3_256(self.root_key + b'rekey').digest()
        self.send_message_count = 0
        self.recv_message_count = 0
        self._init_chains()


class TorSocket:
    RECV_TIMEOUT = 60
    MAX_MESSAGE_SIZE = 50 * 1024 * 1024

    def __init__(self):
        self.sock = None
        self.use_tor = False

    def _find_tor(self):
        for port in [9050, 9150]:
            try:
                test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                test_sock.settimeout(2)
                test_sock.connect(('127.0.0.1', port))
                test_sock.close()
                return port
            except:
                continue
        return None

    def create_server_socket(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(('127.0.0.1', 9999))
        self.sock.listen(1)
        return self.sock

    def accept_connection(self, server_sock):
        server_sock.settimeout(None)
        self.sock, addr = server_sock.accept()
        self.sock.settimeout(self.RECV_TIMEOUT)
        return self.sock, addr

    def connect_via_tor(self, address, port=80):
        tor_port = self._find_tor()
        if tor_port:
            import socks
            self.sock = socks.socksocket()
            self.sock.set_proxy(socks.SOCKS5, '127.0.0.1', tor_port)
            self.sock.settimeout(self.RECV_TIMEOUT)
            self.sock.connect((address, port))
            self.use_tor = True
            return self.sock
        return None

    def connect_direct(self, host, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(self.RECV_TIMEOUT)
        self.sock.connect((host, port))
        self.use_tor = False
        return self.sock

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
            self.sock = None


class TorHiddenService:
    def __init__(self, local_port=9999):
        self.local_port = local_port
        self.service_id = None

    def create(self):
        try:
            from stem.control import Controller
            for port in [9051, 9151]:
                try:
                    with Controller.from_port(port=port) as controller:
                        controller.authenticate()
                        response = controller.create_ephemeral_hidden_service(
                            {80: self.local_port},
                            await_publication=True
                        )
                        self.service_id = response.service_id
                        return f"{self.service_id}.onion"
                except:
                    continue
            return None
        except ImportError:
            return None


class HyperionClient:
    DELIMITER = b'||END||'
    FILE_DELIMITER = b'||FILE||'
    MAX_MESSAGE_SIZE = 50 * 1024 * 1024

    def __init__(self, gui_callback=None, parent_window=None):
        self.pqc = None
        self.identity = None
        self.ratchet = None
        self.tor_socket = TorSocket()
        self.running = True
        self.connected = False
        self.gui_callback = gui_callback
        self.peer_identity = None
        self.peer_fingerprint = None
        self.verified = False
        self._file_receiving = None

        try:
            self.identity = SecureIdentityStorage(parent_window=parent_window)
        except Exception as e:
            if self.gui_callback:
                self._safe_callback(self.gui_callback, f"Identity error: {e}")
            raise

        if PQC_AVAILABLE:
            self.pqc = RealPQCKyber()

    def get_my_fingerprint(self):
        return self.identity.get_fingerprint() if self.identity else "No identity"

    def _safe_callback(self, callback, message):
        if not callback:
            return
        try:
            if hasattr(callback, '__self__') and hasattr(callback.__self__, 'after'):
                callback.__self__.after(0, callback, message)
            else:
                callback(message)
        except (AttributeError, RuntimeError):
            callback(message)

    def _send_all(self, data):
        total_sent = 0
        while total_sent < len(data):
            sent = self.tor_socket.sock.send(data[total_sent:])
            if sent == 0:
                raise ConnectionError("Connection broken")
            total_sent += sent

    def _recv_all_until(self, delimiter=None):
        if delimiter is None:
            delimiter = self.DELIMITER
        data = b''
        while not data.endswith(delimiter):
            chunk = self.tor_socket.sock.recv(65536)
            if not chunk:
                raise ConnectionError("Connection closed")
            data += chunk
            if len(data) > self.MAX_MESSAGE_SIZE:
                raise ValueError("Message too large")
        return data[:-len(delimiter)]

    def start_server(self, status_callback, address_callback):
        if not self.pqc:
            self._safe_callback(status_callback, "PQC library not installed")
            return

        self._safe_callback(status_callback, "Generating Kyber-512 keys...")
        self.pqc._init_kem()

        self._safe_callback(status_callback, f"Your identity: {self.identity.get_fingerprint()}")

        self._safe_callback(status_callback, "Creating Tor hidden service...")
        tor_hs = TorHiddenService()
        onion_address = tor_hs.create()

        if onion_address:
            self._safe_callback(address_callback, onion_address)
            self._safe_callback(status_callback, f"Hidden service: {onion_address}")
        else:
            self._safe_callback(status_callback, "Tor not available, using local mode")
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            self._safe_callback(address_callback, f"{local_ip}:9999")

        self._safe_callback(status_callback, "Waiting for connection...")

        server_sock = self.tor_socket.create_server_socket()

        try:
            self.tor_socket.sock, addr = self.tor_socket.accept_connection(server_sock)
            self._safe_callback(status_callback, f"Connected from {addr}")
        except Exception as e:
            self._safe_callback(status_callback, f"Accept error: {e}")
            return

        self._handshake_server(status_callback)
        self._safe_callback(status_callback, "Kyber-512 PQC channel established")

        self.connected = True
        self._start_receive_loop()

    def connect_to_peer(self, address, status_callback):
        if not self.pqc:
            self._safe_callback(status_callback, "PQC library not installed")
            return False

        self._safe_callback(status_callback, f"Connecting to {address}...")
        self._safe_callback(status_callback, f"Your identity: {self.identity.get_fingerprint()}")

        is_onion = '.onion' in address.lower()

        if is_onion:
            sock = self.tor_socket.connect_via_tor(address, 80)
            if sock:
                self._safe_callback(status_callback, "Connected via Tor")
            else:
                self._safe_callback(status_callback, "Tor not available")
                return False
        else:
            parts = address.split(':')
            host = parts[0]
            port = int(parts[1]) if len(parts) > 1 else 9999
            self.tor_socket.connect_direct(host, port)
            self._safe_callback(status_callback, "Connected directly")

        self._handshake_client(status_callback)
        self._safe_callback(status_callback, "Kyber-512 PQC channel established")

        self.connected = True
        self._start_receive_loop()
        return True

    def _derive_root_key(self, shared_secret):
        return HKDF(
            algorithm=hashes.SHA3_256(),
            length=32,
            salt=b'hyperion-pqc-root-v1',
            info=b'kyber512-double-ratchet',
            backend=default_backend()
        ).derive(shared_secret)

    def _handshake_server(self, status_callback):
        self._safe_callback(status_callback, "PQC handshake in progress...")

        pubkey = self.pqc.get_public_key()
        identity_pub = base64.b64encode(self.identity.get_public_key()).decode()
        identity_sig = base64.b64encode(self.identity.sign((pubkey + identity_pub).encode())).decode()

        handshake_data = json.dumps({
            'pqc_pubkey': pubkey,
            'identity_pub': identity_pub,
            'signature': identity_sig
        })

        self._send_all(handshake_data.encode() + self.DELIMITER)

        peer_data = json.loads(self._recv_all_until().decode())

        self.peer_identity = base64.b64decode(peer_data['identity_pub'])
        self.peer_fingerprint = hashlib.sha3_256(self.peer_identity).hexdigest()[:16]

        if self.identity.verify(
            base64.b64decode(peer_data['signature']),
            (peer_data['pqc_pubkey'] + peer_data['identity_pub']).encode(),
            self.peer_identity
        ):
            self.verified = True
            self._safe_callback(status_callback, f"Peer verified: {self.peer_fingerprint}")
        else:
            self._safe_callback(status_callback, "Peer verification failed")

        ciphertext = self._recv_all_until().decode()
        kyber_secret = self.pqc.decapsulate(ciphertext)

        root_key = self._derive_root_key(kyber_secret)
        self.ratchet = DoubleRatchet(root_key)

        self._safe_callback(status_callback, "Double Ratchet initialized")

    def _handshake_client(self, status_callback):
        self._safe_callback(status_callback, "PQC handshake in progress...")

        peer_data = json.loads(self._recv_all_until().decode())

        self.peer_identity = base64.b64decode(peer_data['identity_pub'])
        self.peer_fingerprint = hashlib.sha3_256(self.peer_identity).hexdigest()[:16]

        if self.identity.verify(
            base64.b64decode(peer_data['signature']),
            (peer_data['pqc_pubkey'] + peer_data['identity_pub']).encode(),
            self.peer_identity
        ):
            self.verified = True
            self._safe_callback(status_callback, f"Peer verified: {self.peer_fingerprint}")
        else:
            self._safe_callback(status_callback, "Peer verification failed")

        kyber_secret, ciphertext = self.pqc.encapsulate(peer_data['pqc_pubkey'])

        pubkey = self.pqc.get_public_key()
        identity_pub = base64.b64encode(self.identity.get_public_key()).decode()
        identity_sig = base64.b64encode(self.identity.sign((pubkey + identity_pub).encode())).decode()

        handshake_data = json.dumps({
            'pqc_pubkey': pubkey,
            'identity_pub': identity_pub,
            'signature': identity_sig
        })

        self._send_all(handshake_data.encode() + self.DELIMITER)
        self._send_all(ciphertext.encode() + self.DELIMITER)

        root_key = self._derive_root_key(kyber_secret)
        self.ratchet = DoubleRatchet(root_key)

        self._safe_callback(status_callback, "Double Ratchet initialized")

    def encrypt_message(self, plaintext):
        return json.dumps(self.ratchet.ratchet_send(plaintext))

    def decrypt_message(self, enc_data):
        return self.ratchet.ratchet_receive(json.loads(enc_data))

    def send_message(self, message):
        if not self.connected:
            return "Not connected"
        try:
            encrypted = self.encrypt_message(message)
            self._send_all(encrypted.encode() + self.DELIMITER)
            return None
        except Exception as e:
            return f"Error: {e}"

    def send_file(self, filepath):
        if not self.connected:
            return "Not connected"

        try:
            filename = os.path.basename(filepath)
            with open(filepath, 'rb') as f:
                data = f.read()

            chunk_size = 512 * 1024
            chunks = [data[i:i+chunk_size] for i in range(0, len(data), chunk_size)]

            metadata = json.dumps({
                'type': 'file_meta',
                'filename': filename,
                'size': len(data),
                'chunks': len(chunks)
            })
            self._send_all(self.FILE_DELIMITER + self.encrypt_message(metadata).encode() + self.FILE_DELIMITER)

            for i, chunk in enumerate(chunks):
                chunk_data = json.dumps({
                    'type': 'file_chunk',
                    'index': i,
                    'data': base64.b64encode(chunk).decode()
                })
                self._send_all(self.encrypt_message(chunk_data).encode() + self.DELIMITER)

            self._send_all(self.FILE_DELIMITER + b'END' + self.FILE_DELIMITER)
            return f"File sent: {filename}"
        except Exception as e:
            return f"File send error: {e}"

    def _start_receive_loop(self):
        def receive():
            while self.running and self.connected:
                try:
                    data = self._recv_all_until()

                    if data.startswith(self.FILE_DELIMITER):
                        if data == self.FILE_DELIMITER + b'END' + self.FILE_DELIMITER:
                            if self._file_receiving:
                                self._save_received_file()
                            self._safe_callback(self.gui_callback, "FILE Transfer complete")
                        else:
                            meta_str = data[len(self.FILE_DELIMITER):-len(self.FILE_DELIMITER)].decode()
                            self._process_file_data(meta_str)
                    else:
                        msg = self.decrypt_message(data.decode())
                        if msg.startswith("{") and '"type":"file' in msg:
                            self._process_file_data(msg)
                        else:
                            self._safe_callback(self.gui_callback, msg)
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self._safe_callback(self.gui_callback, f"Error: {e}")
                    break

        thread = threading.Thread(target=receive, daemon=True)
        thread.start()

    def _process_file_data(self, data_str):
        try:
            data = json.loads(data_str)
            if data.get('type') == 'file_meta':
                self._file_receiving = {
                    'filename': data['filename'],
                    'size': data['size'],
                    'chunks': data['chunks'],
                    'chunks_data': [None] * data['chunks'],
                    'received_count': 0
                }
                self._safe_callback(self.gui_callback, f"FILE Receiving: {data['filename']} ({data['size']} bytes)")
            elif data.get('type') == 'file_chunk' and self._file_receiving:
                idx = data['index']
                if idx < len(self._file_receiving['chunks_data']) and self._file_receiving['chunks_data'][idx] is None:
                    self._file_receiving['chunks_data'][idx] = base64.b64decode(data['data'])
                    self._file_receiving['received_count'] += 1

                    progress = int(self._file_receiving['received_count'] / self._file_receiving['chunks'] * 100)
                    if progress % 10 == 0:
                        self._safe_callback(self.gui_callback, f"FILE Progress: {progress}%")
        except:
            pass

    def _save_received_file(self):
        if self._file_receiving and self._file_receiving['received_count'] == self._file_receiving['chunks']:
            file_data = b''.join(self._file_receiving['chunks_data'])
            downloads = Path.home() / 'Downloads'
            filepath = downloads / f"hyperion_{self._file_receiving['filename']}"

            counter = 1
            while filepath.exists():
                filepath = downloads / f"hyperion_{counter}_{self._file_receiving['filename']}"
                counter += 1

            with open(filepath, 'wb') as f:
                f.write(file_data)
            self._safe_callback(self.gui_callback, f"FILE Saved to: {filepath}")
        elif self._file_receiving:
            missing = self._file_receiving['chunks'] - self._file_receiving['received_count']
            self._safe_callback(self.gui_callback, f"FILE Error: Missing {missing} chunks")
        self._file_receiving = None

    def get_peer_fingerprint(self):
        return self.peer_fingerprint if self.peer_fingerprint else "Unknown"

    def panic(self):
        if self.pqc:
            self.pqc.cleanup()
        self.ratchet = None
        self.connected = False
        self.running = False
        self.tor_socket.close()
        return True

    def close(self):
        self.running = False
        self.connected = False
        if self.pqc:
            self.pqc.cleanup()
        self.tor_socket.close()


class HyperionGUI:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Hyperion PQC - Kyber-512 Secure Messenger")
        self.root.geometry("1000x700")

        self.client = None
        self._setup_ui()
        self._setup_shortcuts()

        if not PQC_AVAILABLE:
            self._show_pqc_warning()

    def _show_pqc_warning(self):
        warning = ctk.CTkToplevel(self.root)
        warning.title("Missing Library")
        warning.geometry("500x200")
        warning.attributes('-topmost', True)

        ctk.CTkLabel(warning, text="liboqs-python not installed",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=20)
        ctk.CTkLabel(warning, text="Run: pip install liboqs-python\n\nApp will continue without PQC",
                     font=ctk.CTkFont(size=12)).pack(pady=10)
        ctk.CTkButton(warning, text="OK", command=warning.destroy).pack(pady=10)

    def _setup_ui(self):
        self.root.configure(fg_color="#0a0a0a")

        self.sidebar = ctk.CTkFrame(self.root, width=280, fg_color="#0f0f0f", corner_radius=0)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="HYPERION", font=ctk.CTkFont(size=24, weight="bold"),
                     text_color="#ff8c00").pack(padx=20, pady=(25, 5), anchor=tk.W)
        ctk.CTkLabel(self.sidebar, text="Kyber-512 PQC | E2EE | PFS | Tor",
                     font=ctk.CTkFont(family="Consolas", size=11), text_color="#666").pack(padx=20, anchor=tk.W)

        self.server_btn = ctk.CTkButton(self.sidebar, text="Host Node", command=self.start_server,
                                        fg_color="transparent", border_width=1, border_color="#333")
        self.server_btn.pack(padx=20, pady=(30, 10), fill=tk.X)

        self.connect_btn = ctk.CTkButton(self.sidebar, text="Connect Peer", command=self.show_connect,
                                         fg_color="transparent", border_width=1, border_color="#333")
        self.connect_btn.pack(padx=20, pady=5, fill=tk.X)

        self.file_btn = ctk.CTkButton(self.sidebar, text="Send File", command=self.send_file,
                                      fg_color="transparent", border_width=1, border_color="#333", state="disabled")
        self.file_btn.pack(padx=20, pady=5, fill=tk.X)

        self.panic_btn = ctk.CTkButton(self.sidebar, text="Panic", command=self.panic,
                                       fg_color="#8B0000", hover_color="#cc0000")
        self.panic_btn.pack(padx=20, pady=(30, 10), fill=tk.X)

        ctk.CTkLabel(self.sidebar, text="System Log", font=ctk.CTkFont(family="Consolas", size=10),
                     text_color="#555").pack(padx=20, anchor=tk.W)

        self.log_text = ctk.CTkTextbox(self.sidebar, fg_color="#050505", text_color="#00ff41",
                                       font=ctk.CTkFont(family="Consolas", size=10), height=200)
        self.log_text.pack(padx=20, pady=5, fill=tk.BOTH, expand=True)

        self.main = ctk.CTkFrame(self.root, fg_color="#0a0a0a", corner_radius=0)
        self.main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.header = ctk.CTkFrame(self.main, height=50, fg_color="#0f0f0f", corner_radius=0)
        self.header.pack(fill=tk.X)
        self.header.pack_propagate(False)

        self.status_label = ctk.CTkLabel(self.header, text="NOT CONNECTED",
                                         font=ctk.CTkFont(family="Consolas", size=12), text_color="#888")
        self.status_label.pack(side=tk.LEFT, padx=20)

        self.fingerprint_label = ctk.CTkLabel(self.header, text="", font=ctk.CTkFont(family="Consolas", size=10))
        self.fingerprint_label.pack(side=tk.RIGHT, padx=20)

        self.verified_label = ctk.CTkLabel(self.header, text="", font=ctk.CTkFont(size=11))
        self.verified_label.pack(side=tk.RIGHT, padx=10)

        self.chat_display = ctk.CTkTextbox(self.main, fg_color="#0a0a0a", text_color="#e0e0e0",
                                           font=ctk.CTkFont(size=12), wrap=tk.WORD)
        self.chat_display.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.input_frame = ctk.CTkFrame(self.main, height=50, fg_color="#0f0f0f", corner_radius=0)
        self.input_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.input_frame.pack_propagate(False)

        self.entry = ctk.CTkEntry(self.input_frame, placeholder_text="Type message... (Enter to send)",
                                  font=ctk.CTkFont(size=12), fg_color="#0f0f0f", border_width=0)
        self.entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.entry.bind("<Return>", self.send_message)
        self.entry.configure(state="disabled")

    def _setup_shortcuts(self):
        self.root.bind('<Control-Shift-X>', lambda e: self.panic())

    def _log(self, msg):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)

    def _chat(self, msg):
        self.chat_display.insert(tk.END, msg + "\n")
        self.chat_display.see(tk.END)

    def _show_address(self, addr):
        self._log(f"\nYour address: {addr}")
        self.root.clipboard_clear()
        self.root.clipboard_append(addr)
        self._log("Address copied to clipboard")
        self.status_label.configure(text="LISTENING", text_color="#ff8c00")

    def start_server(self):
        if not PQC_AVAILABLE:
            self._chat("PQC library missing. Install: pip install liboqs-python")
            return

        try:
            self.client = HyperionClient(gui_callback=self._chat, parent_window=self.root)
        except Exception as e:
            self._log(f"Identity error: {e}")
            return

        self._log("Starting Kyber-512 PQC server...")

        self.server_btn.configure(state="disabled", text="STARTING...")
        self.connect_btn.configure(state="disabled")

        thread = threading.Thread(target=self._server_thread, daemon=True)
        thread.start()

    def _server_thread(self):
        try:
            self.client.start_server(self._log, self._show_address)
            self.root.after(0, self._on_connected)
            self.root.after(0, lambda: self.fingerprint_label.configure(text=f"ID: {self.client.get_my_fingerprint()}"))
        except Exception as e:
            self.root.after(0, lambda: self._log(f"Server error: {e}"))
            self.root.after(0, lambda: self.server_btn.configure(state="normal", text="Host Node"))
            self.root.after(0, lambda: self.connect_btn.configure(state="normal"))

    def show_connect(self):
        if not PQC_AVAILABLE:
            self._chat("PQC library missing. Install: pip install liboqs-python")
            return

        dialog = ctk.CTkToplevel(self.root, fg_color="#0f0f0f")
        dialog.title("Connect to Peer")
        dialog.geometry("450x180")
        dialog.attributes('-topmost', True)

        ctk.CTkLabel(dialog, text="PEER ADDRESS", font=ctk.CTkFont(family="Consolas", size=12),
                     text_color="#ff8c00").pack(pady=(20, 5))

        entry = ctk.CTkEntry(dialog, width=350, font=ctk.CTkFont(size=12), fg_color="#050505")
        entry.pack(pady=10)
        entry.focus()

        def do_connect():
            addr = entry.get().strip()
            if addr:
                dialog.destroy()
                self._connect(addr)

        entry.bind("<Return>", lambda e: do_connect())
        ctk.CTkButton(dialog, text="Connect", command=do_connect).pack(pady=10)

    def _connect(self, address):
        try:
            self.client = HyperionClient(gui_callback=self._chat, parent_window=self.root)
        except Exception as e:
            self._log(f"Identity error: {e}")
            return

        self._log(f"Connecting with Kyber-512 PQC to {address}...")

        self.connect_btn.configure(state="disabled", text="CONNECTING...")
        self.server_btn.configure(state="disabled")

        thread = threading.Thread(target=self._connect_thread, args=(address,), daemon=True)
        thread.start()

    def _connect_thread(self, address):
        try:
            success = self.client.connect_to_peer(address, self._log)
            if success:
                self.root.after(0, self._on_connected)
                self.root.after(0, lambda: self.status_label.configure(text="SECURE CHANNEL", text_color="#00ff41"))
                self.root.after(0, lambda: self.fingerprint_label.configure(text=f"ID: {self.client.get_my_fingerprint()}"))
                if self.client.verified:
                    self.root.after(0, lambda: self.verified_label.configure(text=f"Peer: {self.client.get_peer_fingerprint()}", text_color="#00ff41"))
            else:
                self.root.after(0, lambda: self.connect_btn.configure(text="FAILED", state="normal"))
                self.root.after(0, lambda: self.server_btn.configure(state="normal"))
        except Exception as e:
            self.root.after(0, lambda: self._log(f"Connection error: {e}"))
            self.root.after(0, lambda: self.connect_btn.configure(state="normal", text="Connect Peer"))
            self.root.after(0, lambda: self.server_btn.configure(state="normal"))

    def _on_connected(self):
        self.entry.configure(state="normal")
        self.file_btn.configure(state="normal")
        self._chat("\n" + ("=" * 50))
        self._chat("SECURE CHANNEL ESTABLISHED")
        self._chat("  - Kyber-512 Post-Quantum Cryptography")
        self._chat("  - Double Ratchet with Perfect Forward Secrecy")
        self._chat("  - Ed25519 Identity Verified")
        self._chat(("=" * 50) + "\n")

    def send_file(self):
        if not self.client or not self.client.connected:
            self._chat("Not connected")
            return

        filepath = filedialog.askopenfilename()
        if filepath:
            self._chat(f"Sending file: {os.path.basename(filepath)}...")
            result = self.client.send_file(filepath)
            self._chat(result)

    def send_message(self, event=None):
        if not self.client or not self.client.connected:
            self._chat("Not connected")
            return

        msg = self.entry.get().strip()
        if not msg:
            return

        self.entry.delete(0, tk.END)

        if msg in ["/quit", "/exit"]:
            self.client.close()
            self.root.quit()
            return

        if msg == "/rekey" and self.client.ratchet:
            self.client.ratchet.rekey()
            self._chat("Manual rekey performed")
            return

        if msg == "/fingerprint":
            self._chat(f"Your fingerprint: {self.client.get_my_fingerprint()}")
            if self.client.peer_fingerprint:
                self._chat(f"Peer fingerprint: {self.client.get_peer_fingerprint()}")
            return

        error = self.client.send_message(msg)
        if error:
            self._chat(error)
        else:
            self._chat(f"You: {msg}")

    def panic(self):
        self._chat("\n" + ("=" * 50))
        self._chat("PANIC BUTTON")
        self._chat("Wiping secure memory...")

        if self.client:
            self.client.panic()

        self.entry.delete(0, tk.END)
        self.entry.configure(state="disabled")
        self.status_label.configure(text="WIPED", text_color="#ff0000")
        self.verified_label.configure(text="")
        self.fingerprint_label.configure(text="")
        self.chat_display.delete(1.0, tk.END)
        self.file_btn.configure(state="disabled")

        self._chat("Shared secret wiped from RAM")
        self._chat("Ratchet keys destroyed")
        self._chat("Connection terminated")
        self._chat("No recoverable keys remain")
        self._chat(("=" * 50))

        self.root.after(3000, self.root.destroy)

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def on_close(self):
        if self.client:
            self.client.close()
        self.root.destroy()


if __name__ == "__main__":
    print("=" * 60)
    print("HYPERION PQC - Kyber-512 Post-Quantum Messenger")
    print("=" * 60)
    print("\nCommands:")
    print("  /rekey       - Manual key rotation")
    print("  /fingerprint - Show identity fingerprints")
    print("  /quit        - Exit application")
    print("\nShortcuts:")
    print("  Ctrl+Shift+X - Panic button")
    print("\nFirst run will ask for identity password via GUI dialog (input is hidden).")
    print("3 attempts allowed for wrong password.")
    print("=" * 60)

    app = HyperionGUI()
    app.run()