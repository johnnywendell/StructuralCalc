import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow

def main():
    """Ponto de entrada da aplicação"""
    app = QApplication(sys.argv)
    
    # Configurações da aplicação
    app.setApplicationName("StructuralCalc")
    app.setApplicationVersion("0.1.0")
    
    # Cria e exibe a janela principal
    window = MainWindow()
    window.show()
    
    # Executa o loop de eventos
    sys.exit(app.exec())

if __name__ == "__main__":
    main()