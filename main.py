import tkinter as tk
from gui import PipelineGUI

def main():
    """
    Punto de entrada principal de la aplicación.
    Crea la ventana raíz de Tkinter e inicia la interfaz gráfica.
    """
    root = tk.Tk()
    app = PipelineGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
