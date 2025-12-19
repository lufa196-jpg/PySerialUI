import sys
import serial
import serial.tools.list_ports
from PyQt6 import QtCore, QtWidgets
from PyQt6.QtWidgets import QMessageBox
from guiForm import Ui_MainWindow
from guiPortal import Ui_Form

# class SerialTool():
#     def __init__(self):
#         self.ser = None
#         self.reader_thread = None

class SerialManager:
    _instance = None

    def __new__(cls):
        if not cls._instance:
            cls._instance = super().__new__(cls)
            cls._instance.ser = None
            cls._instance.reader_thread = None
        return cls._instance

    def open(self, port, baud):
        if self.ser and self.ser.is_open:
            return self.ser
        self.ser = serial.Serial(port, baud, timeout=0.1)
        return self.ser

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    def write(self, data: bytes):
        if self.ser and self.ser.is_open:
            self.ser.write(data)

# ---------------------------------------------
# 串口讀取執行緒
# ---------------------------------------------
class SerialReader(QtCore.QThread):
    data_received = QtCore.pyqtSignal(bytes)

    def __init__(self, ser):
        super().__init__()
        self.ser = ser
        self._running = True

    def run(self):
        while self._running:
            if self.ser and self.ser.is_open:
                try:
                    data = self.ser.read_all()
                    if data:
                        self.data_received.emit(data)
                except Exception:
                    pass
            if (self.ser.baudrate == 115200):
                self.msleep(50)
            else:
                self.msleep(300)
    def stop(self):
        self._running = False
        self.wait()


# ---------------------------------------------
# Portal (預設畫面)
# ---------------------------------------------
class PortalWindow(QtWidgets.QWidget, Ui_Form):
    def __init__(self, switch_callback, main_window):
        super().__init__()
        self.setupUi(self)
        self.switch_callback = switch_callback
        self.main_window = main_window
        
        self.refresh_ports()
        self.refreshBtn.clicked.connect(self.refresh_ports)
        self.connectBtn.clicked.connect(self.toggle_connect)
        self.SerM = SerialManager()

    def goto_main(self):
        # 可以在這裡加入檢查邏輯，例如輸入驗證
        self.switch_callback()  # 通知主程式切換畫面

    def refresh_ports(self):
        self.portBox.clear()
        ports = serial.tools.list_ports.comports()
        for port in ports:
            self.portBox.addItem(port.device)

    def toggle_connect(self):
        if self.SerM.ser and self.SerM.ser.is_open:
            if self.SerM.reader_thread:
                self.SerM.reader_thread.stop()
                self.SerM.reader_thread = None
            self.SerM.ser.close()
            self.SerM.ser = None
            self.statusLabel.setText("Status: Disconnect")
            self.connectBtn.setText("Connect")
            return

        try:
            port = self.portBox.currentText()
            baud = int(self.baudBox.currentText())
            self.SerM.ser = serial.Serial(port, baud, timeout=0.1)
            self.statusLabel.setText(f"Status: Connect ({port}, {baud})")
            self.connectBtn.setText("Disconnect")

            self.SerM.reader_thread = SerialReader(self.SerM.ser)
            self.SerM.reader_thread.data_received.connect(self.main_window.display_received_data)
            self.SerM.reader_thread.start()

            self.switch_callback()  # 通知主程式切換畫面
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "錯誤", str(e))
# ---------------------------------------------
# 主功能畫面 (MainWindow)
# ---------------------------------------------
class MainWindow(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self, switch_callback):
        super().__init__()
        self.setupUi(self)
        self.switch_callback = switch_callback

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.send_auto)
        self.SerM = SerialManager()
        self.rx_buffer = bytearray() # 用於儲存接收到的資料
        self.parseDataFlag = False

        self.sendBtn.clicked.connect(self.send_data)
        self.autoTransimitCHB.clicked.connect(self.toggle_auto_send)
        self.connectButton.clicked.connect(self.goto_portal)
        self.settingButton.clicked.connect(self.goto_Setting)
        # self.intervalEdit.editingFinished.connect(self.intervalEditCheck)
        self.intervalEdit.keyReleaseEvent = lambda event: self.intervalEditCheck()
        self.recvText.mouseDoubleClickEvent = lambda event: self.recvText.clear()
        self.actuatorDataReadBtn.clicked.connect(self.read_actuator_data)
        self.actuatorDataSaveBtn.clicked.connect(self.save_actuator_data)

        self.read_status = 0
        self.READCMDRESP = 1
        self.READACUATODATA = 2 
        self.WRITEACUATODATA = 3 

    def goto_portal(self):
        # 可以在這裡加入檢查邏輯，例如輸入驗證
        self.switch_callback()  # 通知主程式切換畫面
    
    def goto_Setting(self):
        self.scrollArea.ensureWidgetVisible(self.actuatoDataLabel)
        
    def send_data(self):
        if not self.SerM.ser or not self.SerM.ser.is_open:
            return

        text = self.inputEdit.text().strip()
        if not text:
            return

        try:
            # data = bytes.fromhex(text) if self.sendHex.isChecked() else text.encode()
            transmitMode = self.transmitModeCOMBO.currentText()
            if transmitMode == "HEX": 
                data = bytes.fromhex(text)
            elif transmitMode == "DEC":
                data = bytes(int(b) for b in text.split())
            elif transmitMode == "ASCII":
                data = text.encode()

            self.SerM.ser.write(data)
            
            if transmitMode == "HEX": 
                text = " ".join(f"0x{b:02X}" for b in data)

            timestamp = QtCore.QDateTime.currentDateTime().toString("hh:mm:ss.zzz")    
            self.recvText.append(f"[Tx] [{timestamp}] {text}")
            # self.recvText.append(
            #     f"[Tx] [{timestamp}] {' '.join(hex(b) for b in data)}"
            #     # f"[Tx] [{timestamp}] {' '.join(str(b) for b in data)}"
            # )
        except Exception as e:
            self.recvText.append(f"傳送失敗: {e}")

    def toggle_auto_send(self):
        if self.autoTransimitCHB.isChecked():
            try:
                interval = int(self.intervalEdit.text())
                interval = max(interval, 10)
                self.timer.start(interval)
                self.recvText.append(f"自動傳送開始，每 {interval} ms")
            except ValueError:
                QtWidgets.QMessageBox.warning(self, "輸入錯誤", "請輸入正確的數字")
        elif self.autoTransimitCHB.isChecked() == False:
            self.timer.stop()
            self.recvText.append("自動傳送停止")

    def send_auto(self):
        self.send_data()

    def intervalEditCheck(self):
        intervalValue = int(self.intervalEdit.text())
        if intervalValue < 10:
            self.intervalEdit.setText("10")

    def display_received_data(self, data: bytes):
        self.rx_buffer.extend(data)
        if self.parseDataFlag == True :
            self.parse_rx_buffer()
        else:
            # 顯示資料
            mode = self.displayMode.currentText()
            if mode == "HEX":
                text = " ".join(f"{b:02X}" for b in packet)
            elif mode == "DEC":
                text = " ".join(str(b) for b in packet)
            else:
                text = packet.decode(errors="ignore")

            timestamp = QtCore.QDateTime.currentDateTime().toString("hh:mm:ss.zzz")
            self.recvText.append(f"[{timestamp}] {text}")

    def uart_cmd_checksum(self, data: bytes) -> bytes:
        # 計算校驗和
        cks = sum(data[0:-1])
        cks = ~cks
        cks = (cks + 1) & 0xFF
        # self.recvText.append(f"{cks:02X}")
        return cks

    def parse_rx_buffer(self):
        # 解析接收緩衝區中的資料
        while True:
            if len(self.rx_buffer) < 3:
                return

            if self.rx_buffer[0] != 0 and self.rx_buffer[1] != 3:
                self.rx_buffer.pop(0)
                continue

            length = self.rx_buffer[2]
            total_len = 3 + length + 1  # header + data + crc

            if len(self.rx_buffer) < total_len:
                return

            self.parseDataFlag = False

            packet = self.rx_buffer[:total_len]
            del self.rx_buffer[:total_len]

            # 顯示資料
            mode = self.displayMode.currentText()
            if mode == "HEX":
                text = " ".join(f"{b:02X}" for b in packet)
            elif mode == "DEC":
                text = " ".join(str(b) for b in packet)
            else:
                text = packet.decode(errors="ignore")

            timestamp = QtCore.QDateTime.currentDateTime().toString("hh:mm:ss.zzz")
            self.recvText.append(f"[{timestamp}] {text}")

            cks = self.uart_cmd_checksum(packet)
            if cks == packet[-1]: 
                # self.recvText.append(f"校驗成功")
                # 處理資料
                self.received_data_process(packet) 
            else:
                self.recvText.append(f"校驗失敗,計算值: {cks:02X},接收值: {packet[-1]:02X}")
                self.read_actuator_data_flag = False

    def received_data_process(self, data: bytes):
        # 在此處理接收到的資料
        match self.read_status:
            case self.READCMDRESP | 0:
                pass

            case self.READACUATODATA:
                # serial number dummy test
                data[3] = ord('S')
                for i in range(4, 39):
                    data[i] = 0x30;  
                serialNumber = data[3:39].decode('ascii').rstrip('\x00')
                MotorVolt = data[39]*256+data[40] 
                MotorLength = data[41]*256+data[42] 
                MotorResolution = data[44]*65536 + data[45]*256+data[46]
                MaxCurrent = data[47]*256+data[48]
                ShortOCP = data[49]*256+data[50]
                RatedCurrent = data[51]*256+data[52]
                OTP0Var = data[53]*256+data[54]
                OTP1Var = data[55]*256+data[56]
                PGMA_1 = data[57]*256+data[58]
                PGMA_2 = data[59]*256+data[60]
                PGMA_3 = data[61]*256+data[62]

                self.serialNoEdit.setText(serialNumber)
                self.motorVoltEdit.setText(str(MotorVolt))
                self.motorLengthEdit.setText(str(MotorLength))
                self.motorResolutionEdit.setText(str(MotorResolution))
                self.maxCurrentEdit.setText(str(MaxCurrent))
                self.shortOCPEdit.setText(str(ShortOCP))
                self.ratedCurrentEdit.setText(str(RatedCurrent))
                self.OTP0Edit.setText(str(OTP0Var))
                self.OTP1Edit.setText(str(OTP1Var))
                self.PGMA1Edit.setText(str(PGMA_1))
                self.PGMA2Edit.setText(str(PGMA_2))
                self.PGMA3Edit.setText(str(PGMA_3))
                self.read_status = 0

            case self.WRITEACUATODATA:
                if data[1] == 0x86:
                    self.read_status = self.READCMDRESP
                    self.save_actuator_data()
                else:
                    self.read_status = 0

            case _:
                self.recvText.append(f"無效資料")

    def send_data(self, data: bytes):
        try:
            self.SerM.ser.write(data)
            self.parseDataFlag = True
        except Exception as e:
            self.recvText.append(f"傳送資料失敗: {e}")       

    def read_actuator_data(self):
        # 發送讀取致動器資料的指令
        if not self.SerM.ser or not self.SerM.ser.is_open:
            return
        
        # 0x00 ,0x03 ,0xA0 ,0x00 ,0x1E ,0x3F
        command = bytes([0x00 ,0x03 ,0xA0 ,0x00 ,0x1E ,0x3F])
        self.send_data(command)
        self.read_status = self.READACUATODATA

    def save_actuator_data(self):  
        # 發送寫入致動器資料的指令
        if not self.SerM.ser or not self.SerM.ser.is_open:
            return

        fields = [
            (self.motorVoltEdit,        2),
            (self.motorLengthEdit,      2),
            (self.motorResolutionEdit,  4),
            (self.maxCurrentEdit,       2),
            (self.shortOCPEdit,         2),
            (self.ratedCurrentEdit,     2),
            (self.OTP0Edit,             2),
            (self.OTP1Edit,             2),
            (self.PGMA1Edit,            2),
            (self.PGMA2Edit,            2),
            (self.PGMA3Edit,            2),
        ]
        dataincmd = bytearray()

        for edit, size in fields:
            if not edit.text().strip():
                QMessageBox.warning(self, "輸入錯誤", f"欄位不可為空")
                return
            value = int(edit.text())
            dataincmd += value.to_bytes(size, byteorder="big")

        if self.read_status == self.READCMDRESP:
            command = bytes([0x00 ,0x10 ,0xA0 ,0x00 ,0x1E])
            # command += bytes([char for char in self.serialNoEdit.text().ljust(36, '\x00').encode('ascii')])
            command += bytes([0]*36)
            command += dataincmd
            cks = self.uart_cmd_checksum(command + bytes([0x00]))   
            command += bytes([cks])

            self.read_status = 0

            text = " ".join(f"{b:02X}" for b in command)
            self.recvText.append(f"{text}")
        else:
            command = bytes([0x00 ,0x06 ,0x10 ,0xF1 ,0x5A ,0xA5 ,0xFA])
            self.read_status = self.WRITEACUATODATA
            self.send_data(command)

class FormSize:
    size_X = 950
    size_Y = 550                        
# ---------------------------------------------
# 主控制器：負責切換畫面
# ---------------------------------------------
class MainController(QtWidgets.QMainWindow, FormSize):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt6 Serial Tool")

        # 使用 QStackedWidget 管理畫面
        self.stack = QtWidgets.QStackedWidget()
        self.setCentralWidget(self.stack)

        # 建立兩個畫面
        self.mainform = MainWindow(self.show_portal_form)
        self.portal = PortalWindow(self.show_main_form, self.mainform)
        # 加入 stack
        self.stack.addWidget(self.portal)
        self.stack.addWidget(self.mainform)

        # 預設顯示 Portal
        self.stack.setCurrentWidget(self.portal)
        
    def show_portal_form(self):
        self.stack.setCurrentWidget(self.portal)
        self.stack.resize(self.size_X, self.size_Y)

    def show_main_form(self):
        self.stack.setCurrentWidget(self.mainform)
        self.stack.resize(self.size_X, self.size_Y)

# ---------------------------------------------
# 程式進入點
# ---------------------------------------------
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    fz = FormSize
    window = MainController()
    window.resize(fz.size_X, fz.size_Y)
    window.show()
    sys.exit(app.exec())
