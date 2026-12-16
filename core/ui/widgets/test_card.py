#!/usr/bin/env python3
"""Widget de tarjeta de prueba para dashboard"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton, QLabel

class TestCard(QPushButton):
   """Tarjeta de prueba en el dashboard con badge de estado resaltado."""
   rightClicked = Signal(str)
   # Colores de fondo de la tarjeta por estado
   COLORS = {
       "NOT_RUN": "#F5F5F5",
       "RUNNING": "#FFE699",
       "PASS":    "#C6EFCE",
       "FAIL":    "#FFC7CE",
       "WARNING": "#FFE699",
       "UNKNOWN": "#F5F5F5",
   }
   # (bg, fg, border, icon) para el badge de estado
   BADGE_STYLES = {
       "PASS":    ("#166534", "#FFFFFF", "#14532D", "✓"),
       "FAIL":    ("#991B1B", "#FFFFFF", "#7F1D1D", "✗"),
       "NOT_RUN": ("#475569", "#FFFFFF", "#334155", "○"),
       "RUNNING": ("#B45309", "#FFFFFF", "#92400E", "▶"),
       "WARNING": ("#B45309", "#FFFFFF", "#92400E", "!"),
       "UNKNOWN": ("#64748B", "#FFFFFF", "#475569", "?"),
   }
   # --- Tamaños del Badge ---
   BADGE_HEIGHT = 16
   BADGE_MARGIN = 4
   BADGE_FONT_SIZE = 7
   def __init__(self, test_name: str, parent=None):
       super().__init__(parent)
       self.test_name = test_name
       self._status = "NOT_RUN"
       self.setFixedSize(170, 80)
       self.setCursor(Qt.PointingHandCursor)
       # Badge hijo (flota encima del botón)
       self._badge = QLabel(self)
       self._badge.setAlignment(Qt.AlignCenter)
       self._badge.setAttribute(Qt.WA_TransparentForMouseEvents, True)
       self._badge.hide()
       self.update_display()
   # ------------------------------------------------------------------
   def set_status(self, status: str):
       """Actualiza el estado de la tarjeta."""
       self._status = (status or "NOT_RUN").upper().replace(" ", "_")
       self.update_display()
   # ------------------------------------------------------------------
   def update_display(self):
       """Actualiza la apariencia de la tarjeta y el badge."""
       if self._status == "UNKNOWN":
           color = "#F8FAFC"
       else:
           color = self.COLORS.get(self._status, "#F1F0EC")
       self.setText(self.test_name)
       self.setStyleSheet(f"""
           QPushButton {{
               background-color: {color};
               color: #202020;
               border: 1px solid #D2D0CE;
               border-radius: 4px;
               font-family: "Segoe UI";
               font-size: 9pt;
               font-weight: 500;
               padding: 6px;
               padding-top: 22px;
               text-align: center;
           }}
           QPushButton:hover {{
               border: 2px solid #3182CE;
           }}
           QPushButton:pressed {{
               background-color: #DDEAF2;
           }}
       """)
       self._update_badge()
       # Forzar repintado de la tarjeta
       self.update()
       self.repaint()
   # ------------------------------------------------------------------
   def _update_badge(self):
       """Actualiza el badge de estado (pill) en la esquina superior."""
       style = self.BADGE_STYLES.get(self._status, self.BADGE_STYLES["UNKNOWN"])
       bg, fg, border, icon = style
       text = f"{icon} {self._status.replace('_', ' ')}"
       self._badge.setText(text)
       self._badge.setStyleSheet(f"""
           QLabel {{
               background-color: {bg};
               color: {fg};
               border: 1px solid {border};
               border-radius: 8px;
               padding: 0px 6px;
               font-family: "Segoe UI";
               font-size: {self.BADGE_FONT_SIZE}pt;
               font-weight: 700;
               letter-spacing: 0px;
           }}
       """)
       fm = self._badge.fontMetrics()
       text_width = fm.horizontalAdvance(text) + 16
       badge_width = max(50, min(text_width, self.width() - 2 * self.BADGE_MARGIN))
       self._badge.setFixedSize(badge_width, self.BADGE_HEIGHT)
       self._badge.move(
           self.width() - badge_width - self.BADGE_MARGIN,
           self.BADGE_MARGIN,
       )
       # Forzar repintado del badge
       self._badge.show()
       self._badge.raise_()
       self._badge.update()
       self._badge.repaint()
   # ------------------------------------------------------------------
   def resizeEvent(self, event):
       """Reposiciona el badge si la tarjeta cambia de tamaño."""
       super().resizeEvent(event)
       if hasattr(self, "_badge") and self._badge is not None:
           self._update_badge()
   # ------------------------------------------------------------------
   def mousePressEvent(self, event):
       if event.button() == Qt.RightButton:
           self.rightClicked.emit(self.test_name)
           return
       super().mousePressEvent(event)