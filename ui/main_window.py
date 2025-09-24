from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QSplitter,
                               QDockWidget, QListWidget, QTextEdit, 
                               QMessageBox, QDialog, QDialogButtonBox, 
                               QComboBox)  # Adicione todos os imports necessários
from PySide6.QtCore import Qt
from ui.widgets.drawing_canvas import DrawingCanvas
from core.models import Point, CrossSection, Material, Structure, Node, Beam, Load, Support


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("StructuralCalc - Análise Estrutural")
        self.setGeometry(100, 100, 1200, 700)
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self):
        """Configura a interface principal"""
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principal
        main_layout = QHBoxLayout(central_widget)
        
        # Cria o canvas de desenho
        self.drawing_canvas = DrawingCanvas()
        
        # Área de propriedades (direita)
        self.properties_widget = self._create_properties_widget()
        
        # Splitter para áreas redimensionáveis
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.drawing_canvas)
        splitter.addWidget(self.properties_widget)
        splitter.setSizes([800, 400])
        
        main_layout.addWidget(splitter)
        
        # Cria a barra de ferramentas e docks
        self._create_toolbar()
        self._create_docks()
    
    def _create_properties_widget(self):
        """Cria o widget de propriedades"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Área de informações do elemento selecionado
        self.element_info = QTextEdit()
        self.element_info.setPlaceholderText("Selecione um elemento para ver suas propriedades...")
        self.element_info.setMaximumHeight(200)
        
        # Lista de elementos da estrutura
        self.elements_list = QListWidget()
        self.elements_list.setMaximumHeight(200)
        
        layout.addWidget(QLabel("Elemento Selecionado:"))
        layout.addWidget(self.element_info)
        layout.addWidget(QLabel("Estrutura:"))
        layout.addWidget(self.elements_list)
        
        return widget
    
    def _create_toolbar(self):
        """Cria a barra de ferramentas superior"""
        toolbar = self.addToolBar("Ferramentas")
        
        # Botões para ferramentas
        btn_select = QPushButton("🔍 Selecionar")
        btn_add_node = QPushButton("⦿ Adicionar Nó")
        btn_add_beam = QPushButton("📏 Adicionar Viga")
        btn_add_load = QPushButton("⬇️ Adicionar Carga")
        btn_set_support = QPushButton("🏗️ Definir Apoio")
        btn_clear = QPushButton("🗑️ Limpar")
        
        toolbar.addWidget(btn_select)
        toolbar.addWidget(btn_add_node)
        toolbar.addWidget(btn_add_beam)
        toolbar.addWidget(btn_add_load)
        toolbar.addWidget(btn_set_support)
        toolbar.addWidget(btn_clear)
        
        # Conecta os botões
        btn_select.clicked.connect(lambda: self.drawing_canvas.set_tool("select"))
        btn_add_node.clicked.connect(lambda: self.drawing_canvas.set_tool("add_node"))
        btn_add_beam.clicked.connect(lambda: self.drawing_canvas.set_tool("add_beam"))
        btn_add_load.clicked.connect(lambda: self.drawing_canvas.set_tool("add_load"))
        btn_set_support.clicked.connect(self._set_support_mode)
        btn_clear.clicked.connect(self.drawing_canvas.clear_structure)
        
        # Adiciona também um label para mostrar a ferramenta atual
        self.tool_label = QLabel("Ferramenta: Selecionar")
        toolbar.addWidget(self.tool_label)
    def _create_docks(self):
        """Cria as dock widgets laterais"""
        # Dock para ferramentas à esquerda
        tools_dock = QDockWidget("Ferramentas", self)
        tools_widget = QWidget()
        tools_layout = QVBoxLayout(tools_widget)
        
        # Adicione aqui mais controles depois
        tools_layout.addWidget(QLabel("Ferramentas de desenho"))
        
        tools_dock.setWidget(tools_widget)
        self.addDockWidget(Qt.LeftDockWidgetArea, tools_dock)
    
    def _connect_signals(self):
        """Conecta os sinais do canvas"""
        self.drawing_canvas.element_selected.connect(self._on_element_selected)
        self.drawing_canvas.structure_changed.connect(self._on_structure_changed)
        self.drawing_canvas.view_changed.connect(self._on_view_changed)
    
    def _on_element_selected(self, element):
        """Atualiza informações quando elemento é selecionado"""
        if element is None:
            self.element_info.setText("Nenhum elemento selecionado")
        elif isinstance(element, Node):
            support_names = {
                "free": "Livre",
                "pinned": "Articulado", 
                "roller": "Móvel",
                "fixed": "Engastado"
            }
            info = f"Tipo: Nó\nID: {element.id}"
            info += f"\nPosição: ({element.position.x:.1f}, {element.position.y:.1f})"
            info += f"\nApoio: {support_names.get(element.support_type, 'Livre')}"
            self.element_info.setText(info)
        elif isinstance(element, Beam):
            info = f"Tipo: Viga\nID: {element.id}"
            info += f"\nComprimento: {element.length:.1f} cm"
            info += f"\nMaterial: {element.material.name}"
            info += f"\nSeção: {element.section.name}"
            self.element_info.setText(info)
        elif isinstance(element, Load):
            info = f"Tipo: Carga\nID: {element.id}"
            info += f"\nValor: {element.value} kN"
            info += f"\nPosição: {element.position:.2f}L"
            info += f"\nViga: {element.beam.id}"
            self.element_info.setText(info)
    
    def _on_structure_changed(self):
        """Atualiza lista quando estrutura muda"""
        self.elements_list.clear()
        for node in self.drawing_canvas.structure.nodes:
            self.elements_list.addItem(f"Nó {node.id} - ({node.position.x:.1f}, {node.position.y:.1f})")
        for beam in self.drawing_canvas.structure.beams:
            self.elements_list.addItem(f"Viga {beam.id} - N{beam.start_node.id} a N{beam.end_node.id}")
    def _on_view_changed(self):
        """Atualiza informações quando a view muda"""
        zoom_percent = int(self.drawing_canvas.zoom_factor * 100)
        instructions = f"Zoom: {zoom_percent}% | "
        instructions += "Roda do mouse: Zoom | "
        instructions += "Botão do meio: Pan | "
        instructions += "Space: Pan temporário | "
        instructions += "Delete: Deletar elemento"
        self.statusBar().showMessage(instructions)
    def _set_support_mode(self):
        """Entra no modo de definição de apoio"""
        if self.drawing_canvas.selected_element and isinstance(self.drawing_canvas.selected_element, Node):
            self._show_support_dialog(self.drawing_canvas.selected_element)
        else:
            QMessageBox.information(self, "Definir Apoio", "Selecione um nó primeiro para definir o tipo de apoio.")

    def _show_support_dialog(self, node: Node):
        """Mostra dialog para definir tipo de apoio"""
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QVBoxLayout, QComboBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Definir Apoio - Nó {node.id}")
        layout = QVBoxLayout(dialog)
        
        combo = QComboBox()
        combo.addItem("Livre", "free")
        combo.addItem("Articulado", "pinned")
        combo.addItem("Móvel", "roller")
        combo.addItem("Engastado", "fixed")
        
        # Seleciona o tipo atual
        current_index = combo.findData(node.support_type)
        if current_index >= 0:
            combo.setCurrentIndex(current_index)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        
        layout.addWidget(QLabel("Tipo de apoio:"))
        layout.addWidget(combo)
        layout.addWidget(buttons)
        
        if dialog.exec() == QDialog.Accepted:
            support_type = combo.currentData()
            node.support_type = support_type
            self.drawing_canvas.structure_changed.emit()
            self.drawing_canvas.update()