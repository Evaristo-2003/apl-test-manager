from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QHBoxLayout
)
from PySide6.QtCore import Qt, Signal
 
class CollapsibleGroup(QWidget):
 
    # NUEVA SEÑAL: Se emite cuando el usuario da clic en Play
    run_group_requested = Signal(str)
 
    def __init__(self, title: str):
        super().__init__()
 
        self._title = title
        self._expanded = True
        self._summary = ""
        self.main_layout = QVBoxLayout(self)
        
        # Contenedor para el encabezado (Botón toggle + Botón play)
        header_layout = QHBoxLayout()
        header_layout.setAlignment(Qt.AlignCenter)
 
        self.btn_toggle = QPushButton(
            f"▼ {title}"
        )
        self.btn_toggle.setFixedWidth(350)
        self.btn_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_toggle.clicked.connect(self.toggle)
 
        from core.ui.styles import AppStyles
        self.btn_toggle.setStyleSheet(AppStyles.GROUP_HEADER)
        
        # Botón de Play para el grupo
        self.btn_run_group = QPushButton("▶")
        self.btn_run_group.setToolTip(f"Run all tests in {title}")
        self.btn_run_group.setCursor(Qt.PointingHandCursor)
        self.btn_run_group.setFixedSize(28, 28)
        self.btn_run_group.setStyleSheet("""
            QPushButton {
                background-color: #16A34A;
                color: white;
            
                border-top: 2px solid #4ADE80;
                border-left: 2px solid #4ADE80;
            
                border-right: 2px solid #14532D;
                border-bottom: 2px solid #14532D;
            
                border-radius: 4px;
            
                font-weight: bold;
                font-size: 14px;
            }
            
            QPushButton:hover {
                background-color: #22C55E;
            }
            
            QPushButton:pressed {
                background-color: #15803D;
            
                border-top: 2px solid #14532D;
                border-left: 2px solid #14532D;
            
                border-right: 2px solid #4ADE80;
                border-bottom: 2px solid #4ADE80;
            }
 
        """)
        self.btn_run_group.clicked.connect(self._on_run_clicked)
 
        header_layout.addWidget(self.btn_toggle)
        header_layout.addWidget(self.btn_run_group)
        
        self.main_layout.addLayout(header_layout)
 
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
 
        # Iniciar cerrado
        self._expanded = False
        self.content.hide()
        self.btn_toggle.setText(f"▶ {self._title}")
 
        self.main_layout.addWidget(self.content)
 
    def _on_run_clicked(self):
        """Emite la señal con el nombre del grupo para que el controlador lo ejecute."""
        self.run_group_requested.emit(self._title)
 
    def toggle(self):
        self._expanded = not self._expanded
        self.content.setVisible(self._expanded)
        self.refresh_title()
 
    def update_summary(self, passed: int, total: int):
        self._summary = f"({passed}/{total} PASS)"
        self.refresh_title()
 
    def refresh_title(self):
        icon = "▼" if self._expanded else "▶"
        self.btn_toggle.setText(f"{icon} {self._title} {self._summary}")
 