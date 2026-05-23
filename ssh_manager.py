import os
import paramiko


class SSHManager:
    def __init__(self):
        self.connections: dict = {}

    def connect(self, session_id: str, pem_file: str, ip: str) -> dict:
        try:
            if session_id in self.connections:
                try:
                    self.connections[session_id].close()
                except Exception:
                    pass

            pem_path = os.path.expanduser(pem_file.strip())
            if not os.path.exists(pem_path):
                return {"success": False, "message": f"PEM file not found: {pem_path}"}

            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            # Try RSA first, fall back to Ed25519
            try:
                key = paramiko.RSAKey.from_private_key_file(pem_path)
            except paramiko.ssh_exception.SSHException:
                key = paramiko.Ed25519Key.from_private_key_file(pem_path)

            client.connect(hostname=ip.strip(), username="ubuntu", pkey=key, timeout=15)
            self.connections[session_id] = client
            return {"success": True, "message": f"Connected to {ip} successfully"}
        except FileNotFoundError:
            return {"success": False, "message": f"PEM file not found: {pem_file}"}
        except paramiko.AuthenticationException:
            return {"success": False, "message": "Authentication failed. Check your PEM file."}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def run(self, session_id: str, command: str) -> dict:
        if session_id not in self.connections:
            return {"success": False, "message": "No active SSH connection. Please reconnect."}
        try:
            client = self.connections[session_id]
            _, stdout, stderr = client.exec_command(command, timeout=60)
            output = stdout.read().decode(errors="replace").strip()
            error = stderr.read().decode(errors="replace").strip()
            exit_code = stdout.channel.recv_exit_status()
            return {
                "success": exit_code == 0,
                "output": output,
                "error": error,
                "exit_code": exit_code
            }
        except Exception as e:
            return {"success": False, "output": "", "error": str(e), "exit_code": -1}

    def disconnect(self, session_id: str):
        if session_id in self.connections:
            try:
                self.connections[session_id].close()
            except Exception:
                pass
            del self.connections[session_id]
