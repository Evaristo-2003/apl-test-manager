# core/ui/widgets/startup_dialog.py
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QFrame
from PySide6.QtCore import Qt
class StartupDialog(QDialog):
   def __init__(self, parent=None):
       super().__init__(parent)
       self.setWindowTitle("ATS | Inicio")
       self.setFixedSize(340, 260) # Más pequeño y compacto
       self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
       self.setAttribute(Qt.WA_TranslucentBackground) # Permite bordes redondeados reales
       # Contenedor principal (Fondo de la tarjeta)
       layout = QVBoxLayout(self)
       layout.setContentsMargins(0, 0, 0, 0)
       card = QFrame()
       card.setStyleSheet("""
           QFrame {
               background-color: #F3F2F1; /* Fondo gris claro de tu app */
               border-radius: 12px;
               border: 1px solid #D2D0CE;
           }
       """)
       card_layout = QVBoxLayout(card)
       card_layout.setContentsMargins(20, 25, 20, 20)
       card_layout.setSpacing(10)
       # Línea de acento superior (Opcional, le da un toque moderno)
       accent_line = QFrame()
       accent_line.setFixedHeight(4)
       accent_line.setStyleSheet("background-color: #3182CE; border-radius: 2px;")
       card_layout.addWidget(accent_line)
       # Título
       title_label = QLabel("SFC Requerido")
       title_label.setAlignment(Qt.AlignCenter)
       title_label.setStyleSheet("""
           color: #2D3748; /* Azul oscuro/gris de tu app */
           font-size: 18px;
           font-weight: bold;
           font-family: 'Segoe UI';
           margin-top: 5px;
           margin-bottom: 5px;
       """)
       card_layout.addWidget(title_label)
       # Texto informativo
       info_label = QLabel()
       info_label.setWordWrap(True)
       info_label.setText(
           "<div style='color: #4A5568; font-size: 13px; font-family: \"Segoe UI\"; text-align: center; line-height: 1.4;'>"
           "Escanea o ingresa un <b style='color: #2B6CB0;'>SFC válido</b> para comenzar.<br>"
           "La interfaz permanecerá bloqueada hasta validarlo."
           "</div>"
       )
       info_label.setAlignment(Qt.AlignCenter)
       card_layout.addWidget(info_label)
       card_layout.addStretch() # Empuja el botón hacia abajo
       # Botón de OK
       btn_ok = QPushButton("OK")
       btn_ok.setCursor(Qt.PointingHandCursor)
       btn_ok.setFixedSize(110, 32)
       btn_ok.setStyleSheet("""
           QPushButton {
               background-color: #2D3748; /* Botón gris oscuro/azulado de tu app */
               color: white;
               border-radius: 6px;
               font-weight: bold;
               font-family: 'Segoe UI';
               font-size: 12px;
               border: none;
           }
           QPushButton:hover {
               background-color: #4A5568; /* Hover un poco más claro */
           }
           QPushButton:pressed {
               background-color: #1A202C; /* Click más oscuro */
           }
       """)
       btn_ok.clicked.connect(self.accept)
       # Layout para centrar el botón
       btn_layout = QHBoxLayout()
       btn_layout.addStretch()
       btn_layout.addWidget(btn_ok)
       btn_layout.addStretch()
       card_layout.addLayout(btn_layout)
       layout.addWidget(card)
   @staticmethod
   def show_message(parent=None):
       """Método estático para mostrar el diálogo fácilmente."""
       dialog = StartupDialog(parent)
       dialog.exec()