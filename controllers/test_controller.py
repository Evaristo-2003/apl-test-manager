import time
from PySide6.QtWidgets import QApplication
from core.ui.workers.test_worker import run_test_in_thread
class TestController:
   def __init__(self, test_service, button_repo, log_callback, dashboard_callback, result_callback):
       self.test_service = test_service
       self.button_repo = button_repo
       self.log = log_callback
       self.update_dashboard = dashboard_callback
       self.show_result = result_callback
       self.test_results = {}
       self.test_status = {}
       self.completed_tests = set()
       self.usb3_tests_completed = False
       self.usb_mode = "USB3"
       # Variables para la cola de grupos
       self._group_queue = []
       self._group_index = 0
   def start_test(self, test_name):
       button = self.button_repo.get_by_label(test_name)
       if not button:
           self.log(f"❌ Botón no encontrado: {test_name}")
           return
       if test_name == "USB3 to USB2" and self.usb_mode != "USB3":
           self.log("⚠️ Error: Ya estás en modo USB2. Para regresar usa 'USB2 to USB3'.")
           return
       if test_name == "USB2 to USB3" and self.usb_mode != "USB2":
           self.log("⚠️ Error: Ya estás en modo USB3. No es necesario cambiar.")
           return
       if test_name in ["USB3_3 number of port", "USB3_3 Iperf Test"]:
           if self.usb_mode != "USB3":
               self.log("⚠️ Error: Esta prueba requiere MODO USB3. Ejecuta primero: USB2 to USB3")
               return
       if test_name in ["USB2 number of port", "USB2 Iperf Test", "USB3_2 number of port", "USB3_2 Iperf Test"]:
           if self.usb_mode != "USB2":
               self.log("⚠️ Error: Esta prueba requiere MODO USB2. Ejecuta primero: USB3 to USB2")
               return
       self.test_status[test_name] = "RUNNING"
       self.update_dashboard()
       def execute():
           return self.test_service.execute_test(button, usb_mode=self.usb_mode)
       runnable = run_test_in_thread(
           execute,
           on_finished=self.on_test_finished,
           on_log=self.log,
           on_error=lambda e: self.log(f"❌ {e}")
       )
       self._current_runnable = runnable
   def on_test_finished(self, result):
       self.test_results[result.test_name] = result
       self.test_status[result.test_name] = result.status
       if result.test_name == "USB3 to USB2" and result.status == "PASS":
           self.usb_mode = "USB2"
           self.log("✅ USB MODE = USB2")
       if result.test_name == "USB2 to USB3" and result.status == "PASS":
           self.usb_mode = "USB3"
           self.log("✅ USB MODE = USB3")
       self.update_dashboard()
       self.show_result(result)
   def run_all_sequence(self):
       self.log("🚀 INICIANDO SECUENCIA COMPLETA")
       button = self.button_repo.get_by_label("All sequence")
       if not button:
           self.log("❌ Secuencia no encontrada")
           return
       run_test_in_thread(
           self.test_service.execute_test,
           button,
           on_finished=self.on_test_finished,
           on_log=self.log,
           on_error=lambda e: self.log(f"❌ {e}")
       )
   def run_dashboard_sequence(self):
       self.log("🚀 INICIANDO DASHBOARD SEQUENCE (TODAS)")
       return run_test_in_thread(
           self._dashboard_sequence_worker,
           on_log=self.log,
           on_error=lambda e: self.log(f"❌ {e}")
       )
   def _dashboard_sequence_worker(self):
       test_names = [
           name for name in self.button_repo.get_test_names() if name != "All sequence"
       ]
       self._execute_sequential_list(test_names)
       return "DONE"
   # ============================================================
   # LÓGICA DE EJECUCIÓN POR GRUPO (Asíncrona no bloqueante)
   # ============================================================
   def run_group_sequence(self, test_names):
       self.log(f"🚀 INICIANDO SECUENCIA DE GRUPO ({len(test_names)} pruebas)")
       # Preparamos la cola
       self._group_queue = list(test_names)
       self._group_index = 0
       # Arrancamos la primera prueba
       self._run_next_in_group()
   def _run_next_in_group(self):
       """Ejecuta la siguiente prueba en la cola del grupo."""
       if self._group_index >= len(self._group_queue):
           self.log("✅ Secuencia de grupo finalizada")
           return
       test_name = self._group_queue[self._group_index]
       self._group_index += 1
       button = self.button_repo.get_by_label(test_name)
       if not button:
           self._run_next_in_group() # Saltar si no existe
           return
       # Validaciones de modo USB (igual que en start_test)
       if test_name in ["USB3_3 number of port", "USB3_3 Iperf Test"] and self.usb_mode != "USB3":
           self.log(f"⚠️ Saltando {test_name}: Requiere MODO USB3")
           self._run_next_in_group()
           return
       if test_name in ["USB2 number of port", "USB2 Iperf Test", "USB3_2 number of port", "USB3_2 Iperf Test"] and self.usb_mode != "USB2":
           self.log(f"⚠️ Saltando {test_name}: Requiere MODO USB2")
           self._run_next_in_group()
           return
       # Marcar como RUNNING
       self.test_status[test_name] = "RUNNING"
       self.update_dashboard()
       # Ejecutamos la prueba individual
       def execute():
           return self.test_service.execute_test(button, usb_mode=self.usb_mode)
       # Usamos run_test_in_thread para no bloquear la UI
       runnable = run_test_in_thread(
           execute,
           on_finished=self._on_group_test_finished,
           on_log=self.log,
           on_error=lambda e: self.log(f"❌ {e}")
       )
       self._current_runnable = runnable
   def _on_group_test_finished(self, result):
       """Se llama cuando UNA prueba del grupo termina. Luego lanza la siguiente."""
       # Guardar resultado
       self.test_results[result.test_name] = result
       self.test_status[result.test_name] = result.status
       # Manejo de cambio de modo USB
       if result.test_name == "USB3 to USB2" and result.status == "PASS":
           self.usb_mode = "USB2"
           self.log("✅ USB MODE = USB2")
       if result.test_name == "USB2 to USB3" and result.status == "PASS":
           self.usb_mode = "USB3"
           self.log("✅ USB MODE = USB3")
       # Actualizar UI
       self.update_dashboard()
       self.show_result(result)
       # Lanzar la siguiente prueba de la cola inmediatamente
       self._run_next_in_group()
   # ============================================================
   # MÉTODO AUXILIAR ANTIGUO (Se queda para el RUN ALL)
   # ============================================================
   def _execute_sequential_list(self, test_names):
       for test_name in test_names:
           button = self.button_repo.get_by_label(test_name)
           if not button:
               continue
           if test_name in ["USB3_3 number of port", "USB3_3 Iperf Test"] and self.usb_mode != "USB3":
               self.log(f"⚠️ Saltando {test_name}: Requiere MODO USB3")
               continue
           if test_name in ["USB2 number of port", "USB2 Iperf Test", "USB3_2 number of port", "USB3_2 Iperf Test"] and self.usb_mode != "USB2":
               self.log(f"⚠️ Saltando {test_name}: Requiere MODO USB2")
               continue
           self.test_status[test_name] = "RUNNING"
           self.update_dashboard()
           QApplication.processEvents()
           time.sleep(0.1)
           result = self.test_service.execute_test(button, usb_mode=self.usb_mode)
           self.test_results[test_name] = result
           self.test_status[test_name] = result.status
           if test_name == "USB3 to USB2" and result.status == "PASS":
               self.usb_mode = "USB2"
           if test_name == "USB2 to USB3" and result.status == "PASS":
               self.usb_mode = "USB3"
           self.update_dashboard()
           QApplication.processEvents()
           time.sleep(0.1)