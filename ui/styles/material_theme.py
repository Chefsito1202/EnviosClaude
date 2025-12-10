"""
Tema Material Design para PyQt5.
Estilos modernos similares al prototipo web.
"""

# ==================== TEMA CLARO ====================

MATERIAL_LIGHT = """
/* ========== CONFIGURACIÓN GLOBAL ========== */
QWidget {
    font-family: 'Segoe UI', 'Roboto', Arial, sans-serif;
    font-size: 13px;
    color: #1f2937;
}

QMainWindow {
    background-color: #f9fafb;
}

/* ========== BOTONES ========== */
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #3b82f6, stop:1 #2563eb);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #2563eb, stop:1 #1d4ed8);
}

QPushButton:pressed {
    background: #1e40af;
}

QPushButton:disabled {
    background: #9ca3af;
    color: #e5e7eb;
}

/* Botón de acción secundaria */
QPushButton[class="secondary"] {
    background: white;
    color: #3b82f6;
    border: 2px solid #3b82f6;
}

QPushButton[class="secondary"]:hover {
    background: #eff6ff;
}

/* Botón de peligro */
QPushButton[class="danger"] {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #ef4444, stop:1 #dc2626);
}

QPushButton[class="danger"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #dc2626, stop:1 #b91c1c);
}

/* Botón de éxito */
QPushButton[class="success"] {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #10b981, stop:1 #059669);
}

QPushButton[class="success"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #059669, stop:1 #047857);
}

/* ========== INPUTS ========== */
QLineEdit, QTextEdit, QPlainTextEdit {
    background: white;
    border: 2px solid #e5e7eb;
    border-radius: 10px;
    padding: 8px 12px;
    color: #1f2937;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 2px solid #3b82f6;
    background: white;
}

/* ========== COMBOBOX ========== */
QComboBox {
    background: white;
    border: 2px solid #e5e7eb;
    border-radius: 10px;
    padding: 8px 12px;
    color: #1f2937;
}

QComboBox:hover {
    border: 2px solid #9ca3af;
}

QComboBox:focus {
    border: 2px solid #3b82f6;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #6b7280;
    margin-right: 10px;
}

QComboBox QAbstractItemView {
    background: white;
    border: 2px solid #e5e7eb;
    border-radius: 10px;
    selection-background-color: #dbeafe;
    selection-color: #1f2937;
    padding: 5px;
}

/* ========== TABLAS ========== */
QTableWidget {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    gridline-color: #f3f4f6;
    selection-background-color: #dbeafe;
    selection-color: #1f2937;
}

QTableWidget::item {
    padding: 8px;
    border: none;
}

QTableWidget::item:selected {
    background: #dbeafe;
    color: #1f2937;
}

QTableWidget::item:hover {
    background: #f3f4f6;
}

QHeaderView::section {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #f9fafb, stop:1 #f3f4f6);
    color: #6b7280;
    padding: 10px;
    border: none;
    border-bottom: 2px solid #e5e7eb;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
}

QHeaderView::section:hover {
    background: #f3f4f6;
}

/* ========== TABS ========== */
QTabWidget::pane {
    border: none;
    background: transparent;
}

QTabBar::tab {
    background: transparent;
    color: #6b7280;
    padding: 12px 20px;
    margin-right: 4px;
    border: none;
    border-bottom: 3px solid transparent;
    font-weight: 600;
    font-size: 14px;
}

QTabBar::tab:hover {
    color: #1f2937;
    background: #f9fafb;
}

QTabBar::tab:selected {
    color: #3b82f6;
    border-bottom: 3px solid #3b82f6;
    background: transparent;
}

/* ========== GROUPBOX ========== */
QGroupBox {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    padding: 20px;
    margin-top: 15px;
    font-weight: 600;
    color: #1f2937;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 5px 10px;
    background: white;
    color: #3b82f6;
    border-radius: 6px;
}

/* ========== SCROLLBAR ========== */
QScrollBar:vertical {
    background: #f3f4f6;
    width: 12px;
    border-radius: 6px;
}

QScrollBar::handle:vertical {
    background: #cbd5e1;
    border-radius: 6px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}

QScrollBar:horizontal {
    background: #f3f4f6;
    height: 12px;
    border-radius: 6px;
}

QScrollBar::handle:horizontal {
    background: #cbd5e1;
    border-radius: 6px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background: #94a3b8;
}

QScrollBar::add-line, QScrollBar::sub-line {
    border: none;
    background: none;
}

/* ========== STATUSBAR ========== */
QStatusBar {
    background: white;
    border-top: 1px solid #e5e7eb;
    color: #6b7280;
    padding: 5px;
    font-size: 12px;
}

/* ========== LABELS ========== */
QLabel {
    color: #1f2937;
    font-weight: 500;
}

QLabel[class="title"] {
    font-size: 24px;
    font-weight: 700;
    color: #1f2937;
}

QLabel[class="subtitle"] {
    font-size: 14px;
    color: #6b7280;
    font-weight: 400;
}

/* ========== SPINBOX ========== */
QSpinBox, QDoubleSpinBox {
    background: white;
    border: 2px solid #e5e7eb;
    border-radius: 10px;
    padding: 8px 12px;
    color: #1f2937;
}

QSpinBox:focus, QDoubleSpinBox:focus {
    border: 2px solid #3b82f6;
}

/* ========== CHECKBOX ========== */
QCheckBox {
    spacing: 8px;
    color: #1f2937;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border: 2px solid #e5e7eb;
    border-radius: 6px;
    background: white;
}

QCheckBox::indicator:hover {
    border: 2px solid #3b82f6;
}

QCheckBox::indicator:checked {
    background: #3b82f6;
    border: 2px solid #3b82f6;
    image: url(none);
}

/* ========== RADIOBUTTON ========== */
QRadioButton {
    spacing: 8px;
    color: #1f2937;
}

QRadioButton::indicator {
    width: 20px;
    height: 20px;
    border: 2px solid #e5e7eb;
    border-radius: 10px;
    background: white;
}

QRadioButton::indicator:hover {
    border: 2px solid #3b82f6;
}

QRadioButton::indicator:checked {
    background: #3b82f6;
    border: 2px solid #3b82f6;
}

/* ========== DIALOG ========== */
QDialog {
    background: white;
    border-radius: 16px;
}

QMessageBox {
    background: white;
}

/* ========== MENU ========== */
QMenuBar {
    background: white;
    border-bottom: 1px solid #e5e7eb;
    padding: 5px;
}

QMenuBar::item {
    background: transparent;
    padding: 8px 12px;
    border-radius: 6px;
}

QMenuBar::item:selected {
    background: #f3f4f6;
}

QMenu {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 5px;
}

QMenu::item {
    padding: 8px 20px;
    border-radius: 6px;
}

QMenu::item:selected {
    background: #f3f4f6;
}
"""

# ==================== COLORES PARA ESTADOS ====================

ESTADO_COLORS = {
    'COTIZADA': {
        'bg': '#dbeafe',
        'text': '#1e40af',
        'border': '#93c5fd'
    },
    'VALIDADA': {
        'bg': '#d1fae5',
        'text': '#065f46',
        'border': '#6ee7b7'
    },
    'PENDIENTE': {
        'bg': '#fed7aa',
        'text': '#9a3412',
        'border': '#fdba74'
    },
    'ENTREGADA': {
        'bg': '#a7f3d0',
        'text': '#064e3b',
        'border': '#6ee7b7'
    },
    'CANCELADA': {
        'bg': '#e5e7eb',
        'text': '#374151',
        'border': '#d1d5db'
    }
}

# ==================== FUNCIONES HELPER ====================

def get_estado_style(estado):
    """
    Retorna el estilo CSS para un badge de estado.
    
    Args:
        estado (str): Estado de la venta
        
    Returns:
        str: CSS style string
    """
    colors = ESTADO_COLORS.get(estado, ESTADO_COLORS['COTIZADA'])
    
    return f"""
        QLabel {{
            background-color: {colors['bg']};
            color: {colors['text']};
            border: 2px solid {colors['border']};
            border-radius: 12px;
            padding: 6px 12px;
            font-weight: 600;
            font-size: 11px;
        }}
    """

def get_card_style(gradient_colors=None):
    """
    Retorna el estilo para una card con gradiente.
    
    Args:
        gradient_colors (tuple): (color_inicio, color_fin) o None para blanco
        
    Returns:
        str: CSS style string
    """
    if gradient_colors:
        return f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                          stop:0 {gradient_colors[0]}, 
                                          stop:1 {gradient_colors[1]});
                border-radius: 16px;
                border: none;
            }}
        """
    else:
        return """
            QFrame {
                background: white;
                border: 1px solid #e5e7eb;
                border-radius: 16px;
            }
        """

def get_header_style():
    """Retorna el estilo para el header de la aplicación."""
    return """
        QWidget {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                      stop:0 #2563eb, stop:1 #1e40af);
            border: none;
        }
        QLabel {
            color: white;
            font-weight: 600;
        }
    """

# ==================== ICONOS EN TEXTO (Emojis) ====================

ICONS = {
    'cotizada': '📝',
    'validada': '✅',
    'pendiente': '⏳',
    'entregada': '📦',
    'cancelada': '❌',
    'stock': '📊',
    'ventas': '💰',
    'cobranza': '💳',
    'entregas': '🚚',
    'devoluciones': '🔄',
    'alerta': '⚠️',
    'exito': '✓',
    'error': '✗',
    'info': 'ℹ️'
}

def get_icon(name):
    """Retorna un icono emoji por nombre."""
    return ICONS.get(name, '•')