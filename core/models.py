from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class Point:
    x: float
    y: float

@dataclass
class Material:
    name: str
    elastic_modulus: float
    
    @classmethod
    def steel(cls):
        return cls("Aço", 200000)
    
    @classmethod
    def concrete(cls):
        return cls("Concreto", 30000)

@dataclass
class CrossSection:
    name: str
    area: float
    inertia: float

@dataclass
class Support:
    """Define os tipos de apoio disponíveis"""
    FIXED = "fixed"       # Engastado
    PINNED = "pinned"     # Apoio articulado
    ROLLER = "roller"     # Apoio móvel
    FREE = "free"         # Livre

@dataclass
class Node:
    id: int
    position: Point
    support_type: str = Support.FREE

@dataclass
class Beam:
    id: int
    start_node: Node
    end_node: Node
    material: Material
    section: CrossSection
    length: float = 0.0
    
    def __post_init__(self):
        # Calcula o comprimento automaticamente
        dx = self.end_node.position.x - self.start_node.position.x
        dy = self.end_node.position.y - self.start_node.position.y
        self.length = (dx**2 + dy**2)**0.5

@dataclass
class Load:
    LOAD_TYPES = {
        "point": "Carga Pontual",
        "distributed": "Carga Distribuída", 
        "moment": "Momento"
    }
    
    id: int
    type: str
    value: float  # kN ou kN/m
    position: float  # Posição relativa (0 a 1) ou (início, fim) para distribuída
    beam: Beam
    direction: str = "vertical"  # vertical, horizontal

class Structure:
    def __init__(self):
        self.nodes: List[Node] = []
        self.beams: List[Beam] = []
        self.loads: List[Load] = []
        self.materials: List[Material] = []
        self.sections: List[CrossSection] = []
        self._next_load_id = 1
    
    def add_node(self, x: float, y: float) -> Node:
        node_id = len(self.nodes) + 1
        node = Node(node_id, Point(x, y))
        self.nodes.append(node)
        return node
    
    def add_beam(self, start_node: Node, end_node: Node, material: Material, section: CrossSection) -> Beam:
        beam_id = len(self.beams) + 1
        beam = Beam(beam_id, start_node, end_node, material, section)
        self.beams.append(beam)
        return beam
    
    def add_load(self, load_type: str, value: float, position: float, beam: Beam, direction: str = "vertical") -> Load:
        load_id = self._next_load_id
        load = Load(load_id, load_type, value, position, beam, direction)
        self.loads.append(load)
        self._next_load_id += 1
        return load
    
    def delete_node(self, node: Node):
        """Remove um nó e todas as vigas conectadas a ele"""
        # Remove vigas conectadas
        beams_to_remove = [beam for beam in self.beams if beam.start_node == node or beam.end_node == node]
        for beam in beams_to_remove:
            self.delete_beam(beam)
        
        # Remove o nó
        if node in self.nodes:
            self.nodes.remove(node)
    
    def delete_beam(self, beam: Beam):
        """Remove uma viga e suas cargas"""
        # Remove cargas associadas
        loads_to_remove = [load for load in self.loads if load.beam == beam]
        for load in loads_to_remove:
            self.loads.remove(load)
        
        # Remove a viga
        if beam in self.beams:
            self.beams.remove(beam)
    
    def delete_load(self, load: Load):
        """Remove uma carga"""
        if load in self.loads:
            self.loads.remove(load)