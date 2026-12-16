import os
import subprocess
import hashlib
import base64
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
class LicenseManager:
   @staticmethod
   def get_hwid():
       """Obtiene el HWID único de esta computadora usando PowerShell."""
       try:
           cmd = 'powershell -NoProfile -Command "(Get-CimInstance Win32_ComputerSystemProduct).UUID"'
           output = subprocess.check_output(
               cmd,
               shell=True,
               creationflags=subprocess.CREATE_NO_WINDOW
           ).decode().strip()
           if not output or "Error" in output:
               cmd = 'powershell -NoProfile -Command "(Get-CimInstance Win32_Processor).ProcessorId"'
               output = subprocess.check_output(
                   cmd,
                   shell=True,
                   creationflags=subprocess.CREATE_NO_WINDOW
               ).decode().strip()
           return hashlib.sha256(output.encode()).hexdigest()
       except Exception:
           return "UNKNOWN_HWID"
   @staticmethod
   def _load_public_key():
       """Lee el archivo public_key.pem que debe estar en la raíz del proyecto."""
       try:
           # Asume que public_key.pem está en la misma carpeta que app.py
           with open("public_key.pem", "rb") as key_file:
               return serialization.load_pem_public_key(key_file.read())
       except FileNotFoundError:
           raise Exception("No se encontró public_key.pem en la raíz del proyecto.")
       except Exception as e:
           raise Exception(f"Error al leer public_key.pem: {e}")
   @classmethod
   def validate_license(cls, license_path="license.lic"):
       """Valida el archivo de licencia contra el HWID de la PC."""
       if not os.path.exists(license_path):
           return False, "No se encontró el archivo de licencia (license.lic)."
       try:
           with open(license_path, "rb") as f:
               license_data = f.read()
           # Decodificar el archivo
           decoded = base64.b64decode(license_data).decode('utf-8')
           parts = decoded.split("|||")
           if len(parts) != 2:
               return False, "Formato de licencia inválido."
           license_hwid, signature_b64 = parts
           # Validar que el HWID de la licencia coincida con esta PC
           current_hwid = cls.get_hwid()
           if license_hwid != current_hwid:
               return False, "La licencia no es válida para esta computadora (HWID no coincide)."
           # Cargar la llave pública y verificar la firma
           public_key = cls._load_public_key()
           signature = base64.b64decode(signature_b64)
           try:
               public_key.verify(
                   signature,
                   license_hwid.encode(),
                   padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
                   hashes.SHA256()
               )
               return True, "Licencia válida."
           except Exception:
               return False, "Licencia corrupta o modificada."
       except Exception as e:
           return False, f"Error al leer la licencia: {e}"