from PySide6.QtWidgets import (QWidget, QMessageBox, QMenu, QInputDialog, 
                               QApplication, QVBoxLayout, QLabel, QComboBox)
from PySide6.QtGui import (QPainter, QPen, QBrush, QFont, QMouseEvent, QKeyEvent, 
                          QWheelEvent, QColor, QPainterPath)
from PySide6.QtCore import Qt, QPointF, Signal, QPoint
from core.models import Point, CrossSection, Material, Structure, Node, Beam, Load, Support

class DrawingCanvas(QWidget):
    structure_changed = Signal()
    element_selected = Signal(object)
    view_changed = Signal()
    
    def __init__(self):
        super().__init__()
        self.structure = Structure()
        self.selected_element = None
        self.dragging = False
        self.drag_start_pos = None
        self.current_tool = "select"
        
        # Configuração de visualização (zoom e pan)
        self.zoom_factor = 1.0
        self.pan_offset = QPointF(0, 0)
        self.is_panning = False
        self.pan_start_pos = None
        
        # Estado temporário
        self.temp_start_node = None
        self.default_material = Material.steel()
        self.default_section = CrossSection("Retangular 20x40", 800, 106666)
        
        # Configuração visual
        self.setMinimumSize(600, 400)
        self.setStyleSheet("background-color: white;")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)  # Para capturar eventos de teclado
        
        self.grid_size = 20
        self.show_grid = True
        
    def mousePressEvent(self, event: QMouseEvent):
        canvas_pos = self._to_canvas_coords(event.position())
        
        if event.button() == Qt.MiddleButton:  # Botão do meio do mouse
            # Inicia o pan
            self.is_panning = True
            self.pan_start_pos = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            return  # Importante: return para não processar outros eventos
        
        if event.button() == Qt.LeftButton:
            if self.current_tool == "add_node":
                self._add_node_at_position(canvas_pos.x(), canvas_pos.y())
            elif self.current_tool == "add_beam":
                self._handle_beam_creation(canvas_pos)
            elif self.current_tool == "add_load":
                self._add_load_at_position(canvas_pos)
            else:  # select tool
                self._select_element_at_position(canvas_pos)
                self.dragging = True
                self.drag_start_pos = canvas_pos
                
        elif event.button() == Qt.RightButton:
            self._show_context_menu(canvas_pos)
        
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        canvas_pos = self._to_canvas_coords(event.position())
        
        if self.is_panning and self.pan_start_pos:
            # Pan da view com botão do meio
            delta = event.pos() - self.pan_start_pos
            self.pan_offset += delta
            self.pan_start_pos = event.pos()
            self.view_changed.emit()
            self.update()
            return  # Importante: return para não processar outros eventos
        
        elif self.dragging and self.selected_element and isinstance(self.selected_element, Node):
            # Move o nó selecionado (com snap to grid)
            grid_x = round(canvas_pos.x() / self.grid_size) * self.grid_size
            grid_y = round(canvas_pos.y() / self.grid_size) * self.grid_size
            
            self.selected_element.position.x = grid_x
            self.selected_element.position.y = grid_y
            self.structure_changed.emit()
            self.update()
        
        else:
            # Atualiza cursor para indicar proximidade com elementos
            self._update_cursor(canvas_pos)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MiddleButton:  # Botão do meio do mouse
            self.is_panning = False
            self.pan_start_pos = None
            self._update_cursor(self._to_canvas_coords(event.position()))
            return
        
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self.drag_start_pos = None

    def wheelEvent(self, event: QWheelEvent):
        """Zoom com roda do mouse"""
        zoom_center = self._to_canvas_coords(event.position())
        
        # Fator de zoom baseado na direção da roda
        zoom_direction = 1 if event.angleDelta().y() > 0 else -1
        zoom_factor = 1.1 if zoom_direction > 0 else 0.9
        
        # Aplica zoom
        self.zoom_factor *= zoom_factor
        self.zoom_factor = max(0.1, min(5.0, self.zoom_factor))  # Limites de zoom
        
        # Ajusta o offset para zoom no ponto do mouse
        self.pan_offset = zoom_center - (zoom_center - self.pan_offset) * zoom_factor
        
        self.view_changed.emit()
        self.update()
        
    def keyPressEvent(self, event: QKeyEvent):
        """Deleção de elementos com tecla Delete e outros atalhos"""
        if event.key() == Qt.Key_Delete and self.selected_element:
            self._delete_selected_element()
        
        # Atalhos de teclado
        elif event.key() == Qt.Key_S and event.modifiers() & Qt.ControlModifier:
            self.current_tool = "select"
            self.setCursor(Qt.ArrowCursor)
        elif event.key() == Qt.Key_N and event.modifiers() & Qt.ControlModifier:
            self.current_tool = "add_node"
            self.setCursor(Qt.CrossCursor)
        elif event.key() == Qt.Key_B and event.modifiers() & Qt.ControlModifier:
            self.current_tool = "add_beam" 
            self.setCursor(Qt.CrossCursor)
        elif event.key() == Qt.Key_L and event.modifiers() & Qt.ControlModifier:
            self.current_tool = "add_load"
            self.setCursor(Qt.CrossCursor)
        elif event.key() == Qt.Key_G:
            self.show_grid = not self.show_grid
            self.update()
        elif event.key() == Qt.Key_Space:  # Space para pan temporário
            self.is_panning = True
            self.setCursor(Qt.ClosedHandCursor)
        elif event.key() == Qt.Key_0:  # Resetar view
            self._reset_view()
        
        event.accept()
    def keyReleaseEvent(self, event: QKeyEvent):
        """Libera o pan quando solta a tecla Space"""
        if event.key() == Qt.Key_Space:
            self.is_panning = False
            self._update_cursor(self._to_canvas_coords(self.mapFromGlobal(self.cursor().pos())))
    
    def _to_canvas_coords(self, pos: QPointF) -> QPointF:
        """Converte coordenadas da tela para coordenadas do canvas (considerando zoom e pan)"""
        x = (pos.x() - self.pan_offset.x()) / self.zoom_factor
        y = (pos.y() - self.pan_offset.y()) / self.zoom_factor
        return QPointF(x, y)
    
    def _to_screen_coords(self, point: Point) -> QPointF:
        """Converte coordenadas do canvas para coordenadas da tela"""
        x = point.x * self.zoom_factor + self.pan_offset.x()
        y = point.y * self.zoom_factor + self.pan_offset.y()
        return QPointF(x, y)
    
    def _update_cursor(self, canvas_pos: QPointF):
        """Atualiza cursor baseado na posição e ferramenta atual"""
        if self.is_panning:
            self.setCursor(Qt.ClosedHandCursor)
            return
        
        if self.current_tool == "select":
            if self._find_nearest_node(canvas_pos.x(), canvas_pos.y(), 10):
                self.setCursor(Qt.PointingHandCursor)
            elif any(self._is_point_near_beam(canvas_pos, beam) for beam in self.structure.beams):
                self.setCursor(Qt.PointingHandCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
        else:
            self.setCursor(Qt.CrossCursor)
    
    def _delete_selected_element(self):
        """Deleta o elemento selecionado"""
        if isinstance(self.selected_element, Node):
            self.structure.delete_node(self.selected_element)
        elif isinstance(self.selected_element, Beam):
            self.structure.delete_beam(self.selected_element)
        elif isinstance(self.selected_element, Load):
            self.structure.delete_load(self.selected_element)
        
        self.selected_element = None
        self.element_selected.emit(None)
        self.structure_changed.emit()
        self.update()
    
    def _add_load_at_position(self, canvas_pos: QPointF):
        """Adiciona carga na posição especificada"""
        beam = None
        for b in self.structure.beams:
            if self._is_point_near_beam(canvas_pos, b):
                beam = b
                break
        
        if beam:
            # Calcula posição relativa na viga
            rel_pos = self._calculate_relative_position(canvas_pos, beam)
            
            # Dialog para entrada dos dados da carga
            value, ok = QInputDialog.getDouble(
                self, "Adicionar Carga", "Valor da carga (kN):", 
                10.0, -1000.0, 1000.0, 2
            )
            
            if ok:
                load = self.structure.add_load("point", value, rel_pos, beam)
                self.structure_changed.emit()
                self.update()
    
    def _calculate_relative_position(self, point: QPointF, beam: Beam) -> float:
        """Calcula a posição relativa de um ponto em uma viga (0 a 1)"""
        # Projeta o ponto na linha da viga
        start = QPointF(beam.start_node.position.x, beam.start_node.position.y)
        end = QPointF(beam.end_node.position.x, beam.end_node.position.y)
        
        line_vec = end - start
        point_vec = point - start
        
        dot_product = point_vec.x() * line_vec.x() + point_vec.y() * line_vec.y()
        line_length_squared = line_vec.x()**2 + line_vec.y()**2
        
        if line_length_squared == 0:
            return 0
        
        return max(0, min(1, dot_product / line_length_squared))
    
    def _show_context_menu(self, canvas_pos: QPointF):
        """Menu de contexto para elementos"""
        # Verifica se clicou em algum elemento
        node = self._find_nearest_node(canvas_pos.x(), canvas_pos.y(), 15)
        beam = None
        for b in self.structure.beams:
            if self._is_point_near_beam(canvas_pos, b):
                beam = b
                break
        
        menu = QMenu(self)
        
        if node:
            self._create_node_context_menu(menu, node)
        elif beam:
            self._create_beam_context_menu(menu, beam, canvas_pos)
        else:
            self._create_canvas_context_menu(menu, canvas_pos)
        
        menu.exec(self.mapToGlobal(self._to_screen_coords(Point(canvas_pos.x(), canvas_pos.y())).toPoint()))
    
    def _create_node_context_menu(self, menu: QMenu, node: Node):
        """Menu de contexto para nó"""
        menu.addAction(f"Nó {node.id}").setEnabled(False)
        menu.addSeparator()
        
        # Ações de apoio
        support_menu = menu.addMenu("Definir Apoio")
        support_menu.addAction("Livre", lambda: self._set_support_type(node, Support.FREE))
        support_menu.addAction("Articulado", lambda: self._set_support_type(node, Support.PINNED))
        support_menu.addAction("Móvel", lambda: self._set_support_type(node, Support.ROLLER))
        support_menu.addAction("Engastado", lambda: self._set_support_type(node, Support.FIXED))
        
        menu.addAction("Deletar", lambda: self._delete_element(node))
    
    def _create_beam_context_menu(self, menu: QMenu, beam: Beam, pos: QPointF):
        """Menu de contexto para viga"""
        menu.addAction(f"Viga {beam.id}").setEnabled(False)
        menu.addSeparator()
        
        # Adicionar carga neste ponto
        rel_pos = self._calculate_relative_position(pos, beam)
        menu.addAction(f"Adicionar Carga ({rel_pos:.2f}L)", 
                      lambda: self._add_load_dialog(beam, rel_pos))
        
        menu.addAction("Deletar", lambda: self._delete_element(beam))
    
    def _create_canvas_context_menu(self, menu: QMenu, pos: QPointF):
        """Menu de contexto para área vazia"""
        menu.addAction("Adicionar Nó Aqui", lambda: self._add_node_at_position(pos.x(), pos.y()))
        menu.addSeparator()
        menu.addAction("Zoom In", lambda: self._zoom(1.2, pos))
        menu.addAction("Zoom Out", lambda: self._zoom(0.8, pos))
        menu.addAction("Resetar View", self._reset_view)
    
    def _set_support_type(self, node: Node, support_type: str):
        """Define o tipo de apoio para um nó"""
        node.support_type = support_type
        self.structure_changed.emit()
        self.update()
    
    def _add_load_dialog(self, beam: Beam, position: float):
        """Dialog para adicionar carga"""
        value, ok = QInputDialog.getDouble(
            self, "Adicionar Carga", "Valor da carga (kN):", 
            10.0, -1000.0, 1000.0, 2
        )
        
        if ok:
            self.structure.add_load("point", value, position, beam)
            self.structure_changed.emit()
            self.update()
    
    def _delete_element(self, element):
        """Deleta um elemento específico"""
        self._delete_selected_element()  # Reusa a lógica existente
    
    def _zoom(self, factor: float, center: QPointF):
        """Aplica zoom programaticamente"""
        self.zoom_factor *= factor
        self.zoom_factor = max(0.1, min(5.0, self.zoom_factor))
        self.pan_offset = center - (center - self.pan_offset) * factor
        self.update()
    
    def _reset_view(self):
        """Reseta a visualização (zoom e pan)"""
        self.zoom_factor = 1.0
        self.pan_offset = QPointF(0, 0)
        self.update()
    
    # ... (mantenha os métodos existentes como _add_node_at_position, _handle_beam_creation, etc.)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Aplica transformações de view
        painter.translate(self.pan_offset)
        painter.scale(self.zoom_factor, self.zoom_factor)
        
        # Desenha o grid
        if self.show_grid:
            self._draw_grid(painter)
        
        # Desenha a estrutura
        self._draw_structure(painter)
        
        # Desenha elemento temporário
        if self.temp_start_node:
            self._draw_temp_beam(painter)
    
    def _draw_grid(self, painter: QPainter):
        """Desenha o grid considerando o zoom"""
        painter.setPen(QPen(QColor(220, 220, 220), 0.5))
        
        # Ajusta o grid baseado no zoom
        effective_grid = max(1, int(self.grid_size * self.zoom_factor))
        if effective_grid < 5:
            return  # Grid muito denso, não desenha
        
        width = int(self.width() / self.zoom_factor)
        height = int(self.height() / self.zoom_factor)
        
        start_x = int(-self.pan_offset.x() / self.zoom_factor / self.grid_size) * self.grid_size
        start_y = int(-self.pan_offset.y() / self.zoom_factor / self.grid_size) * self.grid_size
        
        for x in range(start_x, width + self.grid_size, self.grid_size):
            painter.drawLine(x, 0, x, height)
        
        for y in range(start_y, height + self.grid_size, self.grid_size):
            painter.drawLine(0, y, width, y)
    
    def _draw_structure(self, painter: QPainter):
        """Desenha a estrutura com símbolos de apoio e cargas"""
        # Desenha vigas
        for beam in self.structure.beams:
            self._draw_beam(painter, beam)
        
        # Desenha cargas
        for load in self.structure.loads:
            self._draw_load(painter, load)
        
        # Desenha nós (por último para ficarem sobre as vigas)
        for node in self.structure.nodes:
            self._draw_node(painter, node)
    
    def _draw_node(self, painter: QPainter, node: Node):
        """Desenha nó com símbolo de apoio"""
        x, y = node.position.x, node.position.y
        radius = 6
        
        # Cores baseadas no tipo de apoio
        support_colors = {
            Support.FREE: QColor(100, 100, 100),
            Support.PINNED: QColor(0, 100, 200),
            Support.ROLLER: QColor(0, 150, 0), 
            Support.FIXED: QColor(200, 0, 0)
        }
        
        color = support_colors.get(node.support_type, QColor(100, 100, 100))
        
        # Desenha o nó
        painter.setPen(QPen(Qt.black, 1))
        painter.setBrush(QBrush(color))
        painter.drawEllipse(int(x - radius), int(y - radius), radius * 2, radius * 2)
        
        # Desenha símbolo de apoio
        self._draw_support_symbol(painter, node)
        
        # Seleção
        if self.selected_element == node:
            painter.setPen(QPen(Qt.red, 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(int(x - radius - 2), int(y - radius - 2), (radius + 2) * 2, (radius + 2) * 2)
        
        # Número do nó
        painter.setPen(Qt.black)
        painter.drawText(int(x + radius + 2), int(y - radius - 2), f"N{node.id}")
    
    def _draw_support_symbol(self, painter: QPainter, node: Node):
        """Desenha o símbolo gráfico do apoio"""
        x, y = node.position.x, node.position.y
        
        if node.support_type == Support.PINNED:
            # Triângulo para apoio articulado
            path = QPainterPath()
            path.moveTo(x - 8, y + 15)
            path.lineTo(x, y + 5)
            path.lineTo(x + 8, y + 15)
            path.closeSubpath()
            painter.fillPath(path, QBrush(QColor(0, 100, 200)))
            
        elif node.support_type == Support.ROLLER:
            # Círculos para apoio móvel
            painter.drawEllipse(int(x - 6), int(y + 10), 12, 8)
            painter.drawEllipse(int(x - 3), int(y + 15), 6, 4)
            
        elif node.support_type == Support.FIXED:
            # Retângulo para engastamento
            painter.fillRect(int(x - 10), int(y + 5), 20, 15, QBrush(QColor(200, 0, 0)))
    
    def _draw_load(self, painter: QPainter, load: Load):
        """Desenha uma carga na viga"""
        if load.type != "point":
            return
            
        # Calcula posição absoluta na viga
        start_x, start_y = load.beam.start_node.position.x, load.beam.start_node.position.y
        end_x, end_y = load.beam.end_node.position.x, load.beam.end_node.position.y
        
        load_x = start_x + load.position * (end_x - start_x)
        load_y = start_y + load.position * (end_y - start_y)
        
        # Desenha seta da carga
        arrow_size = 20
        if load.value < 0:  # Carga para cima
            painter.setPen(QPen(Qt.darkGreen, 2))
            painter.drawLine(int(load_x), int(load_y), int(load_x), int(load_y - arrow_size))
            # Ponta da seta
            painter.drawLine(int(load_x), int(load_y - arrow_size), 
                           int(load_x - 5), int(load_y - arrow_size + 10))
            painter.drawLine(int(load_x), int(load_y - arrow_size),
                           int(load_x + 5), int(load_y - arrow_size + 10))
        else:  # Carga para baixo
            painter.setPen(QPen(Qt.darkRed, 2))
            painter.drawLine(int(load_x), int(load_y), int(load_x), int(load_y + arrow_size))
            # Ponta da seta
            painter.drawLine(int(load_x), int(load_y + arrow_size), 
                           int(load_x - 5), int(load_y + arrow_size - 10))
            painter.drawLine(int(load_x), int(load_y + arrow_size),
                           int(load_x + 5), int(load_y + arrow_size - 10))
        
        # Valor da carga
        painter.setPen(Qt.black)
        painter.drawText(int(load_x + 5), int(load_y - 5), f"{abs(load.value)} kN")
        
        # Seleção
        if self.selected_element == load:
            painter.setPen(QPen(Qt.red, 1, Qt.DashLine))
            painter.drawEllipse(int(load_x - 8), int(load_y - 8), 16, 16)
    def clear_structure(self):
        """Limpa toda a estrutura e reseta a view"""
        self.structure = Structure()
        self.selected_element = None
        self.temp_start_node = None
        self._reset_view()  # Reseta zoom e pan também
        self.structure_changed.emit()
        self.update()
    def _find_nearest_node(self, x: float, y: float, max_distance: float = 20) -> Node:
        """Encontra o nó mais próximo da posição especificada"""
        nearest_node = None
        min_distance = float('inf')
        
        for node in self.structure.nodes:
            distance = ((node.position.x - x) ** 2 + (node.position.y - y) ** 2) ** 0.5
            if distance < min_distance and distance < max_distance:
                min_distance = distance
                nearest_node = node
        
        return nearest_node

    def _is_point_near_beam(self, point: QPointF, beam: Beam, max_distance: float = 10) -> bool:
        """Verifica se o ponto está próximo à linha da viga"""
        x, y = point.x(), point.y()
        x1, y1 = beam.start_node.position.x, beam.start_node.position.y
        x2, y2 = beam.end_node.position.x, beam.end_node.position.y
        
        # Fórmula de distância ponto-reta
        if x1 == x2 and y1 == y2:  # Pontos coincidentes
            return False
            
        numerator = abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1)
        denominator = ((y2 - y1) ** 2 + (x2 - x1) ** 2) ** 0.5
        distance = numerator / denominator if denominator != 0 else float('inf')
        
        # Verifica também se está dentro do segmento
        dot1 = (x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)
        dot2 = (x - x2) * (x1 - x2) + (y - y2) * (y1 - y2)
        within_segment = dot1 >= 0 and dot2 >= 0
        
        return distance < max_distance and within_segment

    def _calculate_relative_position(self, point: QPointF, beam: Beam) -> float:
        """Calcula a posição relativa de um ponto em uma viga (0 a 1)"""
        start = QPointF(beam.start_node.position.x, beam.start_node.position.y)
        end = QPointF(beam.end_node.position.x, beam.end_node.position.y)
        
        line_vec = end - start
        point_vec = point - start
        
        dot_product = point_vec.x() * line_vec.x() + point_vec.y() * line_vec.y()
        line_length_squared = line_vec.x()**2 + line_vec.y()**2
        
        if line_length_squared == 0:
            return 0
        
        return max(0, min(1, dot_product / line_length_squared))

    def _select_element_at_position(self, canvas_pos: QPointF):
        """Seleciona o elemento na posição do clique"""
        # Tenta selecionar um nó
        node = self._find_nearest_node(canvas_pos.x(), canvas_pos.y(), max_distance=10)
        if node:
            self.selected_element = node
            self.element_selected.emit(node)
            return
        
        # Tenta selecionar uma viga
        for beam in self.structure.beams:
            if self._is_point_near_beam(canvas_pos, beam):
                self.selected_element = beam
                self.element_selected.emit(beam)
                return
        
        # Tenta selecionar uma carga
        for load in self.structure.loads:
            if load.type == "point":
                start_x, start_y = load.beam.start_node.position.x, load.beam.start_node.position.y
                end_x, end_y = load.beam.end_node.position.x, load.beam.end_node.position.y
                load_x = start_x + load.position * (end_x - start_x)
                load_y = start_y + load.position * (end_y - start_y)
                
                distance = ((load_x - canvas_pos.x()) ** 2 + (load_y - canvas_pos.y()) ** 2) ** 0.5
                if distance < 15:
                    self.selected_element = load
                    self.element_selected.emit(load)
                    return
        
        # Se não clicou em nada, deseleciona
        self.selected_element = None
        self.element_selected.emit(None)
    def _draw_temp_beam(self, painter: QPainter):
        """Desenha a viga temporária durante a criação"""
        if not self.temp_start_node:
            return
        
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        canvas_pos = self._to_canvas_coords(QPointF(mouse_pos.x(), mouse_pos.y()))
        
        x2, y2 = canvas_pos.x(), canvas_pos.y()
        x1, y1 = self.temp_start_node.position.x, self.temp_start_node.position.y
        
        painter.setPen(QPen(Qt.gray, 2, Qt.DashLine))
        painter.drawLine(int(x1), int(y1), int(x2), int(y2))

    def _draw_beam(self, painter: QPainter, beam: Beam):
        """Desenha uma viga"""
        x1, y1 = beam.start_node.position.x, beam.start_node.position.y
        x2, y2 = beam.end_node.position.x, beam.end_node.position.y
        
        pen_width = 3 if self.selected_element == beam else 2
        painter.setPen(QPen(Qt.darkBlue, pen_width))
        painter.drawLine(int(x1), int(y1), int(x2), int(y2))
        
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        painter.setPen(Qt.blue)
        painter.drawText(int(mid_x), int(mid_y), f"V{beam.id}")
    def set_tool(self, tool: str):
        """Define a ferramenta atual"""
        self.current_tool = tool
        self.temp_start_node = None
        
        # Define cursor apropriado
        if tool == "select":
            self.setCursor(Qt.ArrowCursor)
        else:
            self.setCursor(Qt.CrossCursor)
        
        # Emite sinal para atualizar a UI
        self.structure_changed.emit()
    def _create_toolbar(self):
        """Cria a barra de ferramentas superior"""
        toolbar = self.addToolBar("Ferramentas")
        
        # Botões para ferramentas
        btn_select = QPushButton("Selecionar")
        btn_add_node = QPushButton("Adicionar Nó")
        btn_add_beam = QPushButton("Adicionar Viga")
        btn_add_load = QPushButton("Adicionar Carga")
        btn_clear = QPushButton("Limpar")
        
        toolbar.addWidget(btn_select)
        toolbar.addWidget(btn_add_node)
        toolbar.addWidget(btn_add_beam)
        toolbar.addWidget(btn_add_load)
        toolbar.addWidget(btn_clear)
        
        # Conecta os botões
        btn_select.clicked.connect(lambda: self.drawing_canvas.set_tool("select"))
        btn_add_node.clicked.connect(lambda: self.drawing_canvas.set_tool("add_node"))
        btn_add_beam.clicked.connect(lambda: self.drawing_canvas.set_tool("add_beam"))
        btn_add_load.clicked.connect(lambda: self.drawing_canvas.set_tool("add_load"))
        btn_clear.clicked.connect(self.drawing_canvas.clear_structure)
    def _add_node_at_position(self, x: float, y: float):
        """Adiciona um nó na posição especificada"""
        grid_x = round(x / self.grid_size) * self.grid_size
        grid_y = round(y / self.grid_size) * self.grid_size
        
        node = self.structure.add_node(grid_x, grid_y)
        self.structure_changed.emit()
        self.update()
        return node
    def _handle_beam_creation(self, canvas_pos: QPointF):
        """Lida com a criação de vigas (dois cliques)"""
        nearest_node = self._find_nearest_node(canvas_pos.x(), canvas_pos.y())
        
        if not nearest_node:
            nearest_node = self._add_node_at_position(canvas_pos.x(), canvas_pos.y())
        
        if not self.temp_start_node:
            self.temp_start_node = nearest_node
        else:
            if self.temp_start_node != nearest_node:
                beam = self.structure.add_beam(
                    self.temp_start_node, 
                    nearest_node, 
                    self.default_material, 
                    self.default_section
                )
                self.structure_changed.emit()
            
            self.temp_start_node = None
        self.update()