from PyQt5 import QtCore, QtGui, QtWidgets
import socket
import rsa_library
import _pickle as cPickle
import os
import threading
import sys, time


HOST = 'localhost'
PORT = 12346

stop_thread = False

flag = 1
flag_low = 0

unlockCar = 0xfd02

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        global server
        global public_key
        global private_key
        global server_created_flag
        
        # Calea absolută către directorul în care se află Server_gui.py
        base_dir = os.path.dirname(os.path.abspath(__file__))

        MainWindow.setObjectName("MainWindow")
        MainWindow.setFixedSize(600,500)
        MainWindow.setWindowTitle('Server')
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        MainWindow.setCentralWidget(self.centralwidget)
    
        self.centralwidget.setStyleSheet("background-color:white;")
        
        # Start server button
        self.server_start = QtWidgets.QPushButton(MainWindow)
        self.server_start.setText("Start server")
        self.server_start.setStyleSheet("font: bold; font-size: 15px;")
        self.server_start.setGeometry(QtCore.QRect(200, 170, 200, 41))
        self.server_start.clicked.connect(self.start_server)

        # Start server label
        self.server_label = QtWidgets.QLabel(self.centralwidget)
        self.server_label.setGeometry(QtCore.QRect(200, 210, 200, 40))
        self.server_label.setStyleSheet("font:bold;font-size: 15px;qproperty-alignment: AlignCenter;")

        # Key button
        self.key = QtWidgets.QPushButton(self.centralwidget)
        self.key.setGeometry(QtCore.QRect(225,270,150,150))
        key_path = os.path.join(base_dir, 'key.png')
        keyImage = QtGui.QIcon(key_path)
        self.key.setIcon(keyImage)
        self.key.setIconSize(QtCore.QSize(80,80))
        self.key.clicked.connect(self.send_key_data)
        self.key.setEnabled(False)

        # Unlock
        self.unlock = QtWidgets.QLabel(self.centralwidget)
        self.unlock.setGeometry(QtCore.QRect(225,430,150,20))
        self.unlock.setText("Unlock the car!")
        self.unlock.setStyleSheet("font:bold;font-size: 15px;qproperty-alignment: AlignCenter;")

        # Dashboard image
        self.dashboard_label = QtWidgets.QLabel(self.centralwidget)
        self.dashboard_label.setGeometry(QtCore.QRect(120, 280,360,180))
        dashboard_path = os.path.join(base_dir, 'dashboard.png')
        dashboard = QtGui.QImage(QtGui.QImageReader(dashboard_path).read())
        self.dashboard_label.setPixmap(QtGui.QPixmap(dashboard))
        self.dashboard_label.setVisible(False)

        # Airbag image label
        self.airbag_label = QtWidgets.QLabel(self.centralwidget)
        self.airbag_label.setGeometry(QtCore.QRect(290,365,30,30))
        airbag_path = os.path.join(base_dir, 'airbag.png')
        airbag_image = QtGui.QPixmap(airbag_path)
        if not airbag_image.isNull():
            airbag_image = airbag_image.scaled(30, 30, QtCore.Qt.KeepAspectRatio)
            self.airbag_label.setPixmap(airbag_image)
        self.airbag_label.setVisible(False)

        # Ecu defect label
        self.ecu_defect_label = QtWidgets.QLabel(self.centralwidget)
        self.ecu_defect_label.setGeometry(QtCore.QRect(280,365,40,30))
        self.ecu_defect_label.setStyleSheet("font:bold;font-size:12px;color:red")
        self.ecu_defect_label.setVisible(False)
        
        # Continental image
        self.conti_label = QtWidgets.QLabel(self.centralwidget)
        self.conti_label.setGeometry(QtCore.QRect(110, 30, 400, 100))
        conti_path = os.path.join(base_dir, 'rsz_conti.png')
        continental = QtGui.QImage(QtGui.QImageReader(conti_path).read())
        self.conti_label.setPixmap(QtGui.QPixmap(continental))
        
        self.statusbar = QtWidgets.QStatusBar(MainWindow)
        MainWindow.setStatusBar(self.statusbar)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)
        MainWindow.show()

    
############################### EXERCISE 5 ###############################
    def start_server(self):
        global server, public_key, private_key, server_created_flag, conn
        self.key.setEnabled(True)
        self.airbag_label.setVisible(False)
        self.ecu_defect_label.clear()
        self.dashboard_label.setVisible(False)
        self.key.setVisible(True)
        self.unlock.setVisible(True)
        self.images()
      
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(1)
      
        self.server_label.setText("Waiting for client...")
        QtWidgets.QApplication.processEvents()
      
        public_key, private_key = rsa_library.generate_keypair(277, 239)
      
        conn, _ = server.accept()
        server_created_flag = True
      
        self.server_label.setText("Client connected")
      
        keys_data = cPickle.dumps((public_key, private_key))
        conn.send(keys_data)
      
        self.recv_messages() 

############################### EXERCISE 6 ###############################   
    def send_key_data(self):
        global conn, public_key, unlockCar
       
        encrypted_unlock = rsa_library.encrypt(public_key, unlockCar)
        conn.send(cPickle.dumps(encrypted_unlock))

        self.dashboard_label.setVisible(True)
        self.unlock.setVisible(False)
        self.key.setVisible(False)

############################### EXERCISE 7 ###############################   
    def recv_messages(self):
        self.stop_event = threading.Event()
        self.c_thread = threading.Thread(target=self.recv_messages_handler, args=(self.stop_event,))
        self.c_thread.start()

    def recv_messages_handler(self, stop_event):
        global server_created_flag, stop_thread, conn, private_key, flag, flag_low
        while server_created_flag and not stop_event.isSet() and stop_thread == False:
            try:
                data = conn.recv(1024)
                if not data:
                    break
                
                encrypted_msg = cPickle.loads(data)
                
                decrypted_msg = rsa_library.decrypt(private_key, encrypted_msg)
                
                is_low_ok = rsa_library.low_check(decrypted_msg)
                is_num_ok = rsa_library.number_check(decrypted_msg)
                
                flag_low = is_low_ok
                flag = is_num_ok
                
                if not is_low_ok:
                    response = "Corrupted Low"
                elif not is_num_ok:
                    response = "Corrupted High"
                else:
                    response = "OK"
                    
                conn.send(cPickle.dumps(response))
                
            except Exception:
                break

##############################################################     
    def images(self):
        self.c_thread1 = threading.Thread(name='images', target=self.images_handler)
        self.c_thread1.start()

    def images_handler(self):
        global flag
        global flag_low
        global stop_thread 

        while stop_thread == False:
            if flag_low == True and flag == True:
                self.ecu_defect_label.setVisible(False)
                self.airbag_label.setVisible(True)
            elif flag_low == True and flag == False:
                self.airbag_label.setVisible(False)
                self.ecu_defect_label.setVisible(True)
                self.ecu_defect_label.setText('  ECU\nDefect')
            elif flag_low == False and flag == False:
                self.airbag_label.setVisible(False)
                self.ecu_defect_label.setVisible(True)
                self.ecu_defect_label.setText('  ECU\nDefect')
            
    
class MyWindow(QtWidgets.QMainWindow):
    def closeEvent(self, event):
        global stop_thread
        result = QtWidgets.QMessageBox.question(self,
                      "Confirm Exit",
                      "Are you sure you want to exit ?",
                      QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)        

        if result == QtWidgets.QMessageBox.Yes:
            stop_thread = True
            event.accept()
        elif result == QtWidgets.QMessageBox.No:
            event.ignore()

    def center(self):
        frameGm = self.frameGeometry()
        screen = QtWidgets.QApplication.desktop().screenNumber(QtWidgets.QApplication.desktop().cursor().pos())
        centerPoint = QtWidgets.QApplication.desktop().screenGeometry(screen).center()
        frameGm.moveCenter(centerPoint)
        self.move(frameGm.topLeft())

def kill_proc_tree(pid, including_parent=True):    
    try:
        import psutil
        parent = psutil.Process(pid)
        if including_parent:
            parent.kill()
    except Exception:
        pass

def main():
    global server_created_flag
    server_created_flag = False
    import sys
    global app
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = MyWindow()
    ui = Ui_MainWindow()
    ui.setupUi(MainWindow)
    MainWindow.center()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()