#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aplicación principal - ATS (Automatic Test System)"""
import ctypes
import sys
import json
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import (QApplication, QMainWindow, QMessageBox, QWidget, QVBoxLayout, QTextEdit, QPushButton, QTabWidget)
from core.utils.license_manager import LicenseManager
from core.repositories.project_repository import ProjectRepository
from core.services.serial_service import SerialService
from core.services.test_service import TestService
from core.repositories.button_repository import ButtonRepository
from core.ui.styles import AppStyles
from core.ui.workers.test_worker import run_test_in_thread
from core.ui.app_icon import get_app_icon
from controllers.test_controller import TestController
from core.ui.dashboard_view import DashboardView
from core.ui.view.runner_view import RunnerView
from PySide6.QtCore import Qt, QTimer
from core.services.sapme_service import SapmeService
from core.ui.widgets.sapme_control_widget import SapmeControlWidget
from core.state.app_state import app_state
from controllers.fixture_controller import FixtureController
from core.reporting.html_report_builder import HtmlReportBuilder
from core.ui.view.results_view import ResultsView
from core.ui.view.analysis_view import AnalysisView
from core.ui.widgets.startup_dialog import StartupDialog
class MainWindow(QMainWindow):
   """Ventana principal de la aplicación"""
   def __init__(self):
       super().__init__()
       self.setWindowTitle("Automatic Test System")
       self.resize(1280, 800)
       # Inicializar servicios
       self.setWindowIcon(get_app_icon())
       self.serial_service = SerialService()
       self.fixture_controller = FixtureController(
           self.serial_service,
           self.log_message
       )
       self.fixture_controller.analysis_callback = (
           self.on_analysis_failure
       )
       self.test_service = TestService(self.serial_service)
       self.sapme_service = SapmeService()
       self.button_repo = ButtonRepository()
       self.dashboard_controller = None
       self.test_controller = TestController(
           self.test_service,
           self.button_repo,
           self.log_message,
           self.update_dashboard,
           self.show_test_result
       )
       # Configurar callbacks del servicio
       self.test_service.set_callbacks(
           on_progress=self.update_progress,
           on_log=self.log_message
       )
       # Estado
       self.uart_results = []
       self.gpio_results = []
       self.analysis_log = []
       # Configurar UI
       self.sapme_widget = SapmeControlWidget(
           self.load_sapme
       )
       self.tabs = QTabWidget()
       self.tabs.tabBar().setCursor(Qt.PointingHandCursor)
       self._setup_ui()
       self.dashboard_timer = QTimer()
       self.dashboard_timer.timeout.connect(
           self.dashboard_controller.update_dashboard
       )
       # ============================================================
       # Bloqueo inicial por SFC
       # ============================================================
       self._create_lock_overlay()
       self._lock_ui()
       self.setStyleSheet(AppStyles.MAIN)
   # ============================================================
   # MÉTODOS DE BLOQUEO POR SFC
   # ============================================================
   def _create_lock_overlay(self):
       """Crea un widget semitransparente para bloquear SOLO el área de los tabs."""
       self.lock_overlay = QWidget(self)
       self.lock_overlay.setObjectName("lockOverlay")
       self.lock_overlay.setStyleSheet("""
           QWidget#lockOverlay {
               background-color: rgba(0, 0, 0, 120);
           }
       """)
       self.lock_overlay.setAttribute(Qt.WA_StyledBackground, True)
       self.lock_overlay.setAttribute(Qt.WA_TransparentForMouseEvents, False)
       self.lock_overlay.mousePressEvent = self._on_lock_overlay_clicked
       self.lock_overlay.setVisible(False)
   def _lock_ui(self):
       """Bloquea los tabs y coloca el overlay solo sobre ellos."""
       self.tabs.setEnabled(False)
       self.fixture_controller.set_connect_enabled(False)
       self.lock_overlay.setVisible(True)
       self.lock_overlay.raise_()
       def posicionar_overlay():
           if hasattr(self, 'tabs') and self.tabs.isVisible():
               tab_pos = self.tabs.mapTo(self, self.tabs.rect().topLeft())
               self.lock_overlay.setGeometry(
                   tab_pos.x(),
                   tab_pos.y(),
                   self.tabs.width(),
                   self.tabs.height()
               )
               self.lock_overlay.raise_()
       QTimer.singleShot(50, posicionar_overlay)
   def _unlock_ui(self):
       """Desbloquea la UI."""
       self.tabs.setEnabled(True)
       self.lock_overlay.setVisible(False)
       self.fixture_controller.set_connect_enabled(True)
   def _on_lock_overlay_clicked(self, event):
       """Muestra el mensaje de advertencia si el usuario intenta interactuar con la UI bloqueada."""
       print("[DEBUG] Click detectado en el overlay de bloqueo")
       StartupDialog.show_message(self)
   def resizeEvent(self, event):
       """Ajusta el overlay al tamaño de los tabs si está bloqueado."""
       super().resizeEvent(event)
       if hasattr(self, 'lock_overlay') and self.lock_overlay.isVisible():
           if hasattr(self, 'tabs'):
               tab_pos = self.tabs.mapTo(self, self.tabs.rect().topLeft())
               self.lock_overlay.setGeometry(
                   tab_pos.x(),
                   tab_pos.y(),
                   self.tabs.width(),
                   self.tabs.height()
               )
   # ============================================================
   # CONFIGURACIÓN DE UI
   # ============================================================
   def _setup_ui(self):
       """Configura la interfaz de usuario"""
       central = QWidget()
       self.setCentralWidget(central)
       main_layout = QVBoxLayout(central)
       self.sapme_widget = SapmeControlWidget(
           self.load_sapme
       )
       main_layout.addWidget(
           self.sapme_widget
       )
       self.tabs = QTabWidget()
       self.tabs.tabBar().setCursor(Qt.PointingHandCursor)
       main_layout.addWidget(
           self.tabs
       )
       # Tab 2: Dashboard
       dashboard_tab = self._create_dashboard_tab()
       self.tabs.addTab(
           dashboard_tab,
           "Dashboard"
       )
       # Tab 3: Results
       results_tab = self._create_results_tab()
       self.tabs.addTab(
           results_tab,
           "Results"
       )
       # Tab 4: Analysis
       analysis_tab = self._create_analysis_tab()
       self.tabs.addTab(
           analysis_tab,
           "Analysis"
       )
   def _create_dashboard_tab(self):
       (
           tab,
           self.dashboard_cards,
           self.dashboard_groups,
           self.dashboard_controller,
           self.dashboard_summary_label,
           self.dashboard_progress_bar,
           self.dashboard_fixture_widget,
           self.dashboard_run_all_button
       ) = DashboardView.create(
           self.run_dashboard_test,
           self.run_dashboard_sequence,
           self.open_dashboard_result,
           self.test_controller,
           self.button_repo,
           self.log_message,
           self.fixture_controller
       )
       return tab
   def _create_results_tab(self) -> QWidget:
       self.results_view = ResultsView()
       self.results_view.set_export_callback(self.export_results)
       return self.results_view
   # ============================================================
   # LOGS Y ERRORES
   # ============================================================
   def save_analysis_log(self, failure_type, analysis_steps=None):
       Path("analysis_logs").mkdir(exist_ok=True)
       filename = (
           f"analysis_logs/"
           f"{failure_type}_"
           f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
       )
       with open(filename, "w", encoding="utf-8") as f:
           f.write("========================\n")
           f.write("CB LOG\n")
           f.write("========================\n\n")
           try:
               cb_log_list = self.fixture_controller.serial_service.cb_adapter.get_raw_log()
               f.write("".join(cb_log_list))
           except Exception as e:
               f.write(f"[No se pudo obtener log de CB: {e}]\n")
           f.write("\n\n")
           f.write("========================\n")
           f.write("AB LOG\n")
           f.write("========================\n\n")
           try:
               ab_log_list = self.fixture_controller.serial_service.ab_adapter.get_raw_log()
               f.write("".join(ab_log_list))
           except Exception as e:
               f.write(f"[No se pudo obtener log de AB: {e}]\n")
       self.log_message(f"📄 Analysis log saved: {filename}")
       return filename
   def on_analysis_failure(self, failure_type, analysis_steps):
       self.save_analysis_log(failure_type, analysis_steps)
   def log_message(self, text: str):
       timestamp = datetime.now().strftime("%H:%M:%S")
       print(f"[{timestamp}] {text}")
       self.analysis_log.append(f"[{timestamp}] {text}")
   def update_progress(self, current: int, total: int):
       self.log_message(f"Progreso: {current}/{total} ({current/total*100:.0f}%)")
   def update_dashboard(self):
       if self.dashboard_controller:
           self.dashboard_controller.update_dashboard()
   def start_selected_test(self):
       item = self.test_list.currentItem()
       if not item:
           self.log_message("⚠️ Selecciona una prueba")
           return
       self.test_controller.start_test(item.text())
   def safe_log_message(self, text: str):
       try:
           self.log_message(text)
       except Exception:
           pass
   def safe_error_handler(self, error_msg: str):
       self.safe_log_message(f"❌ {error_msg}")
   # ============================================================
   # RESULTADOS
   # ============================================================
   def show_test_result(self, result):
       self.log_message("")
       self.log_message("=" * 70)
       status_icon = "✅" if result.status == "PASS" else "❌" if result.status == "FAIL" else "⏳"
       self.log_message(f"{status_icon} {result.test_name}")
       self.log_message(f"   Estado: {result.status}")
       self.log_message(f"   Duración: {result.duration_ms:.0f}ms")
       if result.metrics:
           self.log_message("   Métricas:")
           for metric in result.metrics:
               unit = f" {metric.unit}" if metric.unit else ""
               self.log_message(f"      • {metric.name}: {metric.value}{unit}")
       if result.verification:
           ver = result.verification
           self.log_message(f"   Verificación: {ver.get('status', 'UNKNOWN')}")
           if ver.get('message'):
               self.log_message(f"   Mensaje: {ver.get('message')}")
       self.log_message("=" * 70)
   def run_all_sequence(self):
       self.test_controller.run_all_sequence()
   def on_sequence_finished(self, result):
       self.log_message("")
       self.log_message("=" * 70)
       self.log_message("SECUENCIA COMPLETA FINALIZADA")
       self.log_message(f"   Estado: {result.status}")
       if result.metrics:
           for metric in result.metrics:
               self.log_message(f"   {metric.name}: {metric.value}")
       self.log_message("=" * 70)
   def run_dashboard_sequence(self):
       self.dashboard_run_all_button.setEnabled(False)
       self.dashboard_run_all_button.setText("⏳ RUNNING...")
       self.dashboard_timer.start(250)
       runnable = self.test_controller.run_dashboard_sequence()
       runnable.signals.finished.connect(
           lambda _: self.dashboard_sequence_finished()
       )
   def run_dashboard_test(self, test_name: str):
       if self.dashboard_controller:
           self.dashboard_controller.run_dashboard_test(test_name)
   def show_test_details(self, item):
       test_name = item.text()
       button = self.button_repo.get_by_label(test_name)
       if button:
           self.log_message(f"📋 {test_name}")
           self.log_message(f"Action: {button.get('action', {})}")
   def export_results(self):
       """Exporta resultados a JSON y HTML"""
       data = {
           'timestamp': datetime.now().isoformat(),
           'results': {k: v.to_dict() if hasattr(v, 'to_dict') else str(v)
                       for k, v in self.test_controller.test_results.items()}
       }
       json_text = json.dumps(data, indent=2, default=str)
       # Obtener SFC y armar el nombre del archivo
       current_sfc = getattr(app_state, "current_sfc", "").strip()
       if current_sfc:
           filename = f"results_{current_sfc.replace(' ', '_')}.json"
       else:
           filename = "results.json"
       if self.results_view.export_json_enabled():
           with open(filename, 'w', encoding='utf-8') as f:
               json.dump(data, f, indent=2, default=str)
           self.log_message(f"JSON exportado a {filename}")
       html_filename = filename.replace(".json", ".html")
       html = HtmlReportBuilder.build(
           self.test_controller.test_results,
           sfc=getattr(app_state, "current_sfc", ""),
           operation=getattr(app_state, "operation", ""),
           project=getattr(app_state, "project", "")
       )
       self.results_view.set_html(html)
       self.results_view.set_json(json_text)
       if self.results_view.export_html_enabled():
           with open(html_filename, "w", encoding="utf-8") as f:
               f.write(html)
           self.log_message(f"HTML exportado a {html_filename}")
       self.log_message(f"Resultados exportados a {filename}")
   def dashboard_sequence_finished(self):
       self.dashboard_timer.stop()
       self.dashboard_controller.update_dashboard()
       self.dashboard_run_all_button.setEnabled(True)
       self.dashboard_run_all_button.setText("RUN ALL TESTS")
       self.log_message("DASHBOARD SEQUENCE FINALIZADA")
   def open_dashboard_result(self, test_name):
       result = self.test_controller.test_results.get(test_name)
       if not result:
           self.log_message(f"⚠️ No hay resultado para {test_name}")
           return
       self.test_controller.show_result(result)
       self.tabs.setCurrentIndex(0)
   # ============================================================
   # CARGA DE SFC
   # ============================================================
   def load_sapme(self, sfc: str):
       new_sfc = sfc.strip()
       source = self.sapme_widget.get_source()
       print(f"[SOURCE] {source}")
       app_state.source = source
       previous_sfc = getattr(app_state, "current_sfc", None)
       print(f"LOAD SOURCE: {source}")
       print(f"LOAD SFC: {new_sfc}")
       sfc_changed = (previous_sfc is not None and previous_sfc != new_sfc)
       if sfc_changed:
           print(f"[NEW SFC] {previous_sfc} -> {new_sfc}")
           self.reset_for_new_sfc()
       self.sapme_widget.set_loading()
       # ============================================================
       # BLOQUE TRY/EXCEPT PARA CAPTURAR ERRORES DE CONEXIÓN A SAPME
       # ============================================================
       try:
           if source == "SAPME":
               success = self.sapme_service.load_sfc(new_sfc)
           else:
               project_repo = ProjectRepository()
               app_state.current_sfc = new_sfc
               app_state.project = project_repo.get_project_from_sfc(new_sfc)
               app_state.operation = "OP_FUNC_PCBA"
               app_state.sapme_ready = False
               app_state.tests_loaded = 0
               app_state.last_sync = datetime.now()
               success = True
       except Exception as e:
           success = False
           # Mostrar el error real en una ventana emergente
           QMessageBox.critical(
               self,
               "Error SAPME",
               f"Error al cargar SFC desde SAPME:\n\n{e}"
           )
       if success:
           app_state.current_sfc = new_sfc
           self.sapme_widget.set_ready(
               operation=app_state.operation,
               tests_loaded=app_state.tests_loaded,
               sync_time=app_state.last_sync.strftime("%H:%M:%S"),
               project=app_state.project
           )
           self.sapme_widget.set_project(app_state.project)
           self.fixture_controller.set_connect_enabled(True)
           self._unlock_ui()
       else:
           self.sapme_widget.set_failed()
   def reset_for_new_sfc(self):
       print("[RESET] Nueva corrida")
       self.test_controller.test_results.clear()
       self.test_controller.test_status.clear()
       for test_name in self.button_repo.get_test_names():
           self.test_controller.test_status[test_name] = "NOT_RUN"
       if hasattr(self, "results_view"):
           self.results_view.set_html("")
           self.results_view.set_json("")
       self.test_controller.completed_tests.clear()
       self.test_controller.usb3_tests_completed = False
       self.test_controller.usb_mode = "USB3"
       self.update_dashboard()
   def _create_analysis_tab(self):
       self.analysis_view = AnalysisView(self.fixture_controller)
       self.analysis_view.btn_refresh_ports.clicked.connect(self.refresh_analysis_ports)
       self.refresh_analysis_ports()
       return self.analysis_view
   def refresh_analysis_ports(self):
       ports = self.serial_service.get_ports()
       self.analysis_view.set_ports(ports)
   def _show_startup_message(self):
       """Muestra un mensaje recordando escanear el SFC al iniciar."""
       StartupDialog.show_message(self)
from PySide6.QtGui import QColor, QPalette
def main():
   """Punto de entrada principal"""
   ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ATS.APLTestSystem.1.0")
   Path("logs").mkdir(exist_ok=True)
   app = QApplication(sys.argv)
   app.setWindowIcon(get_app_icon())
   app.setStyle("Fusion")
   palette = QPalette()
   palette.setColor(QPalette.Window, QColor("#FFFFFF"))
   palette.setColor(QPalette.WindowText, QColor("#202020"))
   palette.setColor(QPalette.Base, QColor("#FFFFFF"))
   palette.setColor(QPalette.AlternateBase, QColor("#F5F5F5"))
   palette.setColor(QPalette.Text, QColor("#202020"))
   palette.setColor(QPalette.Button, QColor("#F0F0F0"))
   palette.setColor(QPalette.ButtonText, QColor("#202020"))
   app.setPalette(palette)
   app.setStyleSheet("""
   QMainWindow { background-color: white; }
   QWidget { background-color: white; color: #202020; }
   QGroupBox { background-color: white; color: #202020; }
   QLabel { color: #202020; }
   """)
   # ============================================================
   # VALIDACIÓN DE LICENCIA
   # ============================================================
   is_valid, message = LicenseManager.validate_license()
   if not is_valid:
       current_hwid = LicenseManager.get_hwid()
       error_box = QMessageBox()
       error_box.setIcon(QMessageBox.Critical)
       error_box.setWindowTitle("Error de Licencia")
       error_box.setText("<b>Licencia no válida o no encontrada</b>")
       error_box.setInformativeText(
           f"{message}\n\n"
           f"Por favor, envía este código al laboratorio de AyR para obtener tu licencia:\n"
           f"<b>HWID: {current_hwid}</b>"
       )
       error_box.setStandardButtons(QMessageBox.Ok)
       error_box.exec()
       sys.exit(1)
   window = MainWindow()
   window.show()

   sys.exit(app.exec())

if __name__ == "__main__":
   main()