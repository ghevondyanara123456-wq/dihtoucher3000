# -*- coding: utf-8 -*-
"""
Secure Authenticator Client - Generated for User 1059117
This file contains embedded cryptographic secrets - keep it confidential!
"""

import importlib.metadata
import subprocess
import sys
import time
import hmac
import hashlib
import base64
import os
from datetime import datetime, timezone

# Auto-install required packages
required = {'requests', 'keyboard', 'cryptography'}
installed = {pkg.metadata['Name'] for pkg in importlib.metadata.distributions()}
missing = required - installed

if missing:
    print("Installing required packages...")
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip'])
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])

import requests
import keyboard
import getpass
from winreg import (HKEY_CURRENT_USER, KEY_QUERY_VALUE, KEY_SET_VALUE,
                    OpenKey, QueryValueEx, REG_BINARY, SetValueEx)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend

# ============================================================================
# EMBEDDED CREDENTIALS (DO NOT SHARE THIS FILE!)
# ============================================================================
USER_ID = '1059117'
SECRET_KEY = 'hjIS0QO06p1CQYRxwtaZkEwppsMphSacwG7wZ4DLXow='  # Base64-encoded 256-bit secret
SERVER_URL = 'https://packetpioneersauthenticator.azurewebsites.net/api/httptrigger1'

# ============================================================================
# CRYPTOGRAPHIC FUNCTIONS
# ============================================================================

def get_machine_fingerprint():
    """Generate unique machine fingerprint for device binding"""
    try:
        # Get stable Windows Machine GUID from registry
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                               r"SOFTWARE\Microsoft\Cryptography", 
                               0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                machine_guid = winreg.QueryValueEx(key, "MachineGuid")[0]
        except:
            # Fallback: use computer name if registry access fails
            import platform
            machine_guid = platform.node()
        
        # MAC Address (stable hardware identifier)
        from uuid import getnode as get_mac
        mac = ':'.join(('%012X' % get_mac())[i:i+2] for i in range(0, 12, 2))
        
        # Username
        username = getpass.getuser()
        
        # Combine and return (unhashed - server will hash it)
        fingerprint = f"{machine_guid}|{mac}|{username}"
        return fingerprint
        
    except Exception as e:
        print(f"Error generating machine fingerprint: {e}")
        return "unknown"

def generate_hmac_signature(user_id, timestamp, secret_key):
    """Generate HMAC-SHA256 signature for request authentication"""
    try:
        secret_bytes = base64.b64decode(secret_key)
        message = f"{user_id}|{timestamp}"
        signature = hmac.new(
            secret_bytes,
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        return base64.b64encode(signature).decode('utf-8')
    except Exception as e:
        print(f"Error generating signature: {e}")
        return None

def decrypt_code(encrypted_data_b64, secret_key):
    """Decrypt AES-256-GCM encrypted Python code"""
    try:
        # Decode base64
        encrypted_data = base64.b64decode(encrypted_data_b64)
        
        # Extract components: iv (16) || authTag (16) || ciphertext
        iv = encrypted_data[:16]
        auth_tag = encrypted_data[16:32]
        ciphertext = encrypted_data[32:]
        
        # Decrypt with AES-GCM
        secret_bytes = base64.b64decode(secret_key)
        aesgcm = AESGCM(secret_bytes)
        
        plaintext = aesgcm.decrypt(iv, ciphertext + auth_tag, None)
        return plaintext.decode('utf-8')
        
    except Exception as e:
        print(f"Decryption failed: {e}")
        print("This may indicate:")
        print("  - Your client secret is incorrect")
        print("  - The server response was tampered with")
        print("  - You're using an outdated client version")
        return None

def verify_response_signature(data, signature_b64, secret_key):
    """Verify server response integrity"""
    try:
        secret_bytes = base64.b64decode(secret_key)
        expected_sig = hmac.new(
            secret_bytes,
            data.encode('utf-8') if isinstance(data, str) else data,
            hashlib.sha256
        ).digest()
        received_sig = base64.b64decode(signature_b64)
        return hmac.compare_digest(expected_sig, received_sig)
    except Exception as e:
        print(f"Signature verification error: {e}")
        return False

# ============================================================================
# AUTHENTICATION & CODE EXECUTION
# ============================================================================

def authenticate_and_fetch_code():
    """Authenticate with server and fetch encrypted Python code"""
    print(f"Authenticating user {USER_ID}...")
    
    # Generate timestamp (ISO 8601 UTC)
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # Generate HMAC signature
    signature = generate_hmac_signature(USER_ID, timestamp, SECRET_KEY)
    if not signature:
        print("Failed to generate authentication signature")
        return None
    
    # Get machine fingerprint for device binding
    machine_id = get_machine_fingerprint()
    
    # Prepare headers
    headers = {
        'X-User-ID': USER_ID,
        'X-Timestamp': timestamp,
        'X-Signature': signature,
        'X-Machine-ID': machine_id
    }
    
    try:
        # Make authenticated request
        print(f"Connecting to server...")
        response = requests.get(SERVER_URL, headers=headers, timeout=10)
        
        # Check response status
        if response.status_code == 401:
            print("Authentication failed - Invalid credentials")
            print("Contact administrator to verify your access")
            return None
        elif response.status_code == 403:
            print("Access denied")
            print(f"Reason: {response.text}")
            return None
        elif response.status_code != 200:
            print(f"Server error: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return None
        
        print("Authentication successful")
        
        # Verify response signature
        response_sig = response.headers.get('X-Response-Signature')
        if response_sig:
            if not verify_response_signature(response.text, response_sig, SECRET_KEY):
                print("WARNING: Server response signature verification failed!")
                print("The response may have been tampered with. Aborting.")
                return None
            print("Response integrity verified")
        
        # Decrypt code
        print("Decrypting code...")
        code = decrypt_code(response.text, SECRET_KEY)
        
        if not code:
            print("Failed to decrypt code")
            return None
        
        print("Code decrypted successfully")
        return code
        
    except requests.exceptions.Timeout:
        print("Connection timeout - Server not responding")
        return None
    except requests.exceptions.ConnectionError:
        print("Connection failed - Check your internet connection")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

def main():
    """Main entry point"""
    print("="*60)
    print("SECURE AUTHENTICATOR CLIENT")
    print(f"User: {USER_ID}")
    print("="*60)
    print()
    
    # Fetch and decrypt code
    code = authenticate_and_fetch_code()
    
    if not code:
        print("\nAuthentication failed - Cannot proceed")
        input("Press Enter to exit...")
        return
    
    print("\nExecuting code...\n")
    print("-"*60)
    
    # Compile code
    try:
        compiled_code = compile(code, '<server>', 'exec')
    except SyntaxError as e:
        print(f"Code compilation error: {e}")
        print("The server may have sent invalid code")
        input("Press Enter to exit...")
        return
    
    # Execute code with proper namespace (allows imports in executed code)
    try:
        # Create execution namespace with access to builtins and __name__
        exec_globals = {
            '__builtins__': __builtins__,
            '__name__': '__main__'  # Required for 'if __name__ == "__main__"' blocks
        }
        exec(compiled_code, exec_globals)
    except SystemExit:
        print("\nScript terminated")
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"\nExecution error: {e}")
        import traceback
        traceback.print_exc()
    
    print("-"*60)
    print("\nScript execution completed")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)
