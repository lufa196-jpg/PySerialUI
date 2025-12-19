from PyQt6 import QtCore, QtWidgets


class Ui_SerialTool(object):
    def setupUi(self, MainWindow):
        MainWindow.setWindowTitle("PyQt6 Serial Control Panel")
        MainWindow.resize(650, 420)
        self.centralwidget = QtWidgets.QWidget(parent=MainWindow)
        layout = QtWidgets.QVBoxLayout(self.centralwidget)

        # ====== Serial Settings ======
        h1 = QtWidgets.QHBoxLayout()
        self.portBox = QtWidgets.QComboBox()
        self.baudBox = QtWidgets.QComboBox()
        self.refreshBtn = QtWidgets.QPushButton("重新整理")
        self.connectBtn = QtWidgets.QPushButton("連線")
        self.statusLabel = QtWidgets.QLabel("狀態：未連線")

        self.baudBox.addItems(["9600", "19200", "38400", "57600", "115200"])
        h1.addWidget(QtWidgets.QLabel("Port:"))
        h1.addWidget(self.portBox)
        h1.addWidget(QtWidgets.QLabel("Baud:"))
        h1.addWidget(self.baudBox)
        h1.addWidget(self.refreshBtn)
        h1.addWidget(self.connectBtn)
        h1.addWidget(self.statusLabel)
        layout.addLayout(h1)

        # ====== Receive Area ======
        self.recvText = QtWidgets.QTextEdit()
        self.recvText.setReadOnly(True)
        layout.addWidget(self.recvText)

        # ====== Display Mode ======
        hmode = QtWidgets.QHBoxLayout()
        hmode.addWidget(QtWidgets.QLabel("顯示模式:"))
        self.displayMode = QtWidgets.QComboBox()
        self.displayMode.addItems(["Decimal", "Hex", "ASCII"])
        hmode.addWidget(self.displayMode)
        hmode.addStretch()
        layout.addLayout(hmode)

        # ====== Send Area ======
        h2 = QtWidgets.QHBoxLayout()
        self.inputEdit = QtWidgets.QLineEdit()
        self.sendBtn = QtWidgets.QPushButton("傳送")
        self.sendHex = QtWidgets.QCheckBox("以16進制輸入")
        h2.addWidget(self.inputEdit)
        h2.addWidget(self.sendBtn)
        h2.addWidget(self.sendHex)
        layout.addLayout(h2)

        # ====== Auto Send ======
        h3 = QtWidgets.QHBoxLayout()
        self.intervalEdit = QtWidgets.QLineEdit("1000")
        self.autoSendBtn = QtWidgets.QPushButton("開始自動傳送")
        self.autoStopBtn = QtWidgets.QPushButton("停止")
        h3.addWidget(QtWidgets.QLabel("週期(ms):"))
        h3.addWidget(self.intervalEdit)
        h3.addWidget(self.autoSendBtn)
        h3.addWidget(self.autoStopBtn)
        layout.addLayout(h3)

        MainWindow.setCentralWidget(self.centralwidget)
