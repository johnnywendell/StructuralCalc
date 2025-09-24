import json
from core.models import Structure

class ProjectManager:
    """Gerencia o salvamento e carregamento de projetos"""
    
    @staticmethod
    def save_structure(structure: Structure, filename: str):
        """Salva a estrutura em arquivo JSON"""
        # Por enquanto, apenas um placeholder
        data = {"version": "0.1.0", "structure": "dados da estrutura"}
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
    
    @staticmethod
    def load_structure(filename: str) -> Structure:
        """Carrega uma estrutura de arquivo JSON"""
        # Por enquanto, retorna estrutura vazia
        return Structure()