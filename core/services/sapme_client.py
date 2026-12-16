import requests
import urllib3
from bs4 import BeautifulSoup
from pathlib import Path
import os
import sys

urllib3.disable_warnings()

USERNAME = "report_user"
PASSWORD = "harman123"
SFC = "420036333048040404062289"
BASE_URL = "https://sapmii-mxqt.harman.com:51501"


def get_safe_data_dir():
    """
    Devuelve una ruta segura para guardar archivos y limpia los temporales viejos.
    """
    documents_path = Path(os.path.expanduser("~")) / "Documents" / "ATS_Data"
    documents_path.mkdir(parents=True, exist_ok=True)
    
    # Limpiar archivos temporales viejos que puedan causar conflictos de lectura
    for pattern in ["*.html", "*.xml", "*.js"]:
        for file in documents_path.glob(pattern):
            try:
                file.unlink()
            except Exception:
                pass
                
    return documents_path


class SapMeClient:

    def __init__(self):
        self.session = requests.Session()
        self.data_dir = get_safe_data_dir()

    def _safe_get(self, url, timeout=60):
        """Hace la petición GET y si la sesión expiró, hace login de nuevo y reintenta."""
        response = self.session.get(url, verify=False, timeout=timeout)
        
        # 401 (No autorizado) o 403 (Prohibido) indican que la sesión de SAP expiró
        if response.status_code in [401, 403]:
            print("\n[WARNING] Sesión de SAP expirada. Reintentando Login automático...")
            try:
                self.login()
                # Reintentamos la petición original con la nueva sesión y la devolvemos
                response = self.session.get(url, verify=False, timeout=timeout)
            except Exception as e:
                print(f"[ERROR] No se pudo reconectar a SAP: {e}")
                
        return response

    def login(self):
        print("[1] Opening login page...")
        login_page_url = f"{BASE_URL}/XMII/Illuminator?service=Personalization"
        
        response = self.session.get(login_page_url, verify=False, timeout=30)
        print(f"Login Page Status: {response.status_code}")

        soup = BeautifulSoup(response.text, "html.parser")
        salt_input = soup.find("input", {"name": "j_salt"})

        if not salt_input:
            raise Exception("Could not find j_salt field")

        j_salt = salt_input["value"]
        print(f"j_salt = {j_salt}")

        login_url = f"{BASE_URL}/XMII/j_security_check?service=Personalization"
        payload = {
            "j_salt": j_salt,
            "j_username": USERNAME,
            "j_password": PASSWORD,
            "uidPasswordLogon": "Log On"
        }

        print("[2] Logging in...")
        login_response = self.session.post(
            login_url,
            data=payload,
            verify=False,
            allow_redirects=True,
            timeout=30
        )

        print(f"Login Status: {login_response.status_code}")
        print(f"Final URL: {login_response.url}")

        print("\nCookies:")
        for cookie in self.session.cookies:
            print(f"  {cookie.name}")

        # Guardamos en la carpeta segura
        login_file = self.data_dir / "login_response.html"
        with open(login_file, "w", encoding="utf-8") as f:
            f.write(login_response.text)

        return login_response
    
    def get_sfc_status(self, sfc):
        print("\n[STATUS] Calling getSFCStatus...")
        url = (
            f"{BASE_URL}/XMII/Runner?transaction=REPORTING15/lifecycle/getSFCStatus"
            f"&in_sfc={sfc}&OutputParameter=xml_output&in_user=report_user"
        )

        response = self._safe_get(url, timeout=60)
        print(f"STATUS: {response.status_code}")

        status_file = self.data_dir / "sfc_status.xml"
        with open(status_file, "w", encoding="utf-8") as f:
            f.write(response.text)

        return response.text

    def get_sfc_asbuild(self, sfc):
        print("\n[ASBUILD] Calling getSfcAsBuild...")
        url = (
            f"{BASE_URL}/XMII/Runner?transaction=REPORTING15/lifecycle/getSfcAsBuild"
            f"&in_sfc={sfc}&OutputParameter=xml_output&in_user=report_user"
        )

        response = self._safe_get(url, timeout=60)
        print(f"ASBUILD Status: {response.status_code}")

        asbuild_file = self.data_dir / "sfc_asbuild.xml"
        with open(asbuild_file, "w", encoding="utf-8") as f:
            f.write(response.text)

        return response.text

    def get_fct_page(self, sfc):
        print("\n[3] Loading FCT report...")
        url = f"{BASE_URL}/XMII/CM/REPORTING15/dc_non_ws.irpt?sfc={sfc}&op=OP_FUNC_PCBA"
        
        # Corregido: Quitamos el verify=False porque _safe_get ya lo maneja internamente
        response = self._safe_get(url, timeout=30)
        print(response.url)
        print(response.history)
        print(f"FCT Status: {response.status_code}")
        print(f"FCT URL: {response.url}")

        fct_file = self.data_dir / "fct_page_full.html"
        with open(fct_file, "w", encoding="utf-8") as f:
            f.write(response.text)
            
        return response

    def get_report_js(self):
        print("\n[4] Downloading JS...")
        js_url = f"{BASE_URL}/XMII/CM/REPORTING15/scripts/dc_non_ws.js"
        
        # Corregido: Quitamos el verify=False
        response = self._safe_get(js_url, timeout=30)
        print(f"JS Status: {response.status_code}")

        js_file = self.data_dir / "dc_non_ws.js"
        with open(js_file, "w", encoding="utf-8") as f:
            f.write(response.text)

        return response.text

    def get_parametrics(self, sfc):
        print("\n[5] Calling getParametricsBySFC...")
        runner_url = (
            f"{BASE_URL}/XMII/Runner?transaction=REPORTING15/lifecycle/getParametricsBySFC"
            f"&in_sfc={sfc}&in_op=OP_FUNC_PCBA&OutputParameter=xml_output&in_user=report_user"
        )

        print("\nURL:")
        print(runner_url)

        # Corregido: Quitamos el verify=False
        response = self._safe_get(runner_url, timeout=60)
        print(f"\nParametrics Status: {response.status_code}")

        if response.status_code != 200:
            raise Exception(f"SAPME error: {response.status_code}")

        return response.text

    def search_ajax_calls(self, js_text):
        print("\n[6] Looking for AJAX endpoints...")
        keywords = ["$.ajax", "$.get", "$.post", "ajax", "url:", "dataTable", "dcTable", "getParametricsBySFC"]
        
        for key in keywords:
            if key.lower() in js_text.lower():
                print(f"FOUND => {key}")
                
        print("\nSearch complete.")


def main():
    client = SapMeClient()
    client.login()
    fct = client.get_fct_page(SFC)
    
    print("\nFIRST 5000 CHARS OF FCT PAGE\n")
    print(fct.text[:5000])
    print("\ndcTable Found:", "dcTable" in fct.text)
    print("WORKING CURRENT Found:", "WORKING CURRENT" in fct.text)
    print("TEST STEP DESCRIPTION Found:", "TEST STEP DESCRIPTION" in fct.text)

    js = client.get_report_js()
    client.search_ajax_calls(js)
    client.get_parametrics(SFC)

    print(f"\nFiles generated in: {client.data_dir}")

if __name__ == "__main__":
    main()