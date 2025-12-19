# main.py
import sys
from PyQt6 import QtCore, QtGui, QtWidgets
from main_window import MainController

def main():
    app = QtWidgets.QApplication(sys.argv)
    window = MainController()
    window.resize(800, 480)
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()