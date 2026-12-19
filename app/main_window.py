# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'main_window.ui'
##
## Created by: Qt User Interface Compiler version 6.11.2
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QGroupBox, QHBoxLayout,
    QLabel, QMainWindow, QMenuBar, QPushButton,
    QSizePolicy, QSpacerItem, QSpinBox, QStatusBar,
    QVBoxLayout, QWidget)
from UI.frequency_range_slider import FrequencyRangeSlider

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        """Создаёт виджеты главного окна и размещает их согласно структуре, сгенерированной из Qt Designer."""
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1320, 900)
        MainWindow.setMinimumSize(QSize(1050, 720))
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.horizontalLayout_3 = QHBoxLayout(self.centralwidget)
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.controlPanel = QWidget(self.centralwidget)
        self.controlPanel.setObjectName(u"controlPanel")
        self.controlPanel.setMinimumSize(QSize(280, 0))
        self.controlPanel.setMaximumSize(QSize(380, 16777215))
        self.verticalLayout_2 = QVBoxLayout(self.controlPanel)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.groupInput = QGroupBox(self.controlPanel)
        self.groupInput.setObjectName(u"groupInput")
        self.verticalLayout_3 = QVBoxLayout(self.groupInput)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.btnLoadSegy = QPushButton(self.groupInput)
        self.btnLoadSegy.setObjectName(u"btnLoadSegy")

        self.verticalLayout_3.addWidget(self.btnLoadSegy)

        self.lblFileName = QLabel(self.groupInput)
        self.lblFileName.setObjectName(u"lblFileName")

        self.verticalLayout_3.addWidget(self.lblFileName)

        self.btnSaveSegy = QPushButton(self.groupInput)
        self.btnSaveSegy.setObjectName(u"btnSaveSegy")
        self.verticalLayout_3.addWidget(self.btnSaveSegy)

        self.btnCloseSegy = QPushButton(self.groupInput)
        self.btnCloseSegy.setObjectName(u"btnCloseSegy")
        self.verticalLayout_3.addWidget(self.btnCloseSegy)

        self.verticalSpacer_3 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_3.addItem(self.verticalSpacer_3)

        self.groupAdjust = QGroupBox(self.groupInput)
        self.groupAdjust.setObjectName(u"groupAdjust")
        self.verticalLayout_4 = QVBoxLayout(self.groupAdjust)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.cmbFilterType = QComboBox(self.groupAdjust)
        self.cmbFilterType.addItem("")
        self.cmbFilterType.addItem("")
        self.cmbFilterType.addItem("")
        self.cmbFilterType.setObjectName(u"cmbFilterType")
        self.cmbFilterType.setEditable(False)

        self.verticalLayout_4.addWidget(self.cmbFilterType)

        self.horizontalLayout_5 = QHBoxLayout()
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.lblLowFreq = QLabel(self.groupAdjust)
        self.lblLowFreq.setObjectName(u"lblLowFreq")

        self.horizontalLayout_5.addWidget(self.lblLowFreq)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_5.addItem(self.horizontalSpacer_2)

        self.sbLowFrequency = QSpinBox(self.groupAdjust)
        self.sbLowFrequency.setObjectName(u"sbLowFrequency")
        self.sbLowFrequency.setRange(1, 100)
        self.sbLowFrequency.setSuffix(u" Гц")
        self.sbLowFrequency.setKeyboardTracking(False)

        self.horizontalLayout_5.addWidget(self.sbLowFrequency)


        self.verticalLayout_4.addLayout(self.horizontalLayout_5)

        self.horizontalLayout_6 = QHBoxLayout()
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.lblHighFreq = QLabel(self.groupAdjust)
        self.lblHighFreq.setObjectName(u"lblHighFreq")

        self.horizontalLayout_6.addWidget(self.lblHighFreq)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_6.addItem(self.horizontalSpacer)

        self.sbHighFrequency = QSpinBox(self.groupAdjust)
        self.sbHighFrequency.setObjectName(u"sbHighFrequency")
        self.sbHighFrequency.setRange(2, 100)
        self.sbHighFrequency.setSuffix(u" Гц")
        self.sbHighFrequency.setKeyboardTracking(False)

        self.horizontalLayout_6.addWidget(self.sbHighFrequency)


        self.verticalLayout_4.addLayout(self.horizontalLayout_6)

        self.frequencyRangeSlider = FrequencyRangeSlider(self.groupAdjust)
        self.frequencyRangeSlider.setObjectName(u"frequencyRangeSlider")
        self.verticalLayout_4.addWidget(self.frequencyRangeSlider)

        self.lblOrder = QLabel(self.groupAdjust)
        self.lblOrder.setObjectName(u"lblOrder")

        self.verticalLayout_4.addWidget(self.lblOrder)

        self.sbFilterOrder = QSpinBox(self.groupAdjust)
        self.sbFilterOrder.setObjectName(u"sbFilterOrder")
        self.sbFilterOrder.setMinimum(0)
        self.sbFilterOrder.setMaximum(10)

        self.verticalLayout_4.addWidget(self.sbFilterOrder)

        self.btnApplyFilter = QPushButton(self.groupAdjust)
        self.btnApplyFilter.setObjectName(u"btnApplyFilter")

        self.verticalLayout_4.addWidget(self.btnApplyFilter)

        self.btnResetFilterSettings = QPushButton(self.groupAdjust)
        self.btnResetFilterSettings.setObjectName(u"btnResetFilterSettings")
        self.verticalLayout_4.insertWidget(self.verticalLayout_4.count() - 1, self.btnResetFilterSettings)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_4.addItem(self.verticalSpacer)


        self.verticalLayout_3.addWidget(self.groupAdjust)


        self.verticalLayout_2.addWidget(self.groupInput)


        self.horizontalLayout_2.addWidget(self.controlPanel)

        self.visualizationPanel = QWidget(self.centralwidget)
        self.visualizationPanel.setObjectName(u"visualizationPanel")
        self.visualizationPanel.setMinimumSize(QSize(500, 0))
        self.verticalLayout_5 = QVBoxLayout(self.visualizationPanel)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.groupSeismic = QGroupBox(self.visualizationPanel)
        self.groupSeismic.setObjectName(u"groupSeismic")
        self.horizontalLayout_4 = QHBoxLayout(self.groupSeismic)
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.verticalLayout_6 = QVBoxLayout()
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.originalSeismicWidget = QWidget(self.groupSeismic)
        self.originalSeismicWidget.setObjectName(u"originalSeismicWidget")
        self.originalSeismicWidget.setMinimumSize(QSize(260, 0))
        self.verticalLayout_9 = QVBoxLayout(self.originalSeismicWidget)
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.labelBeforFilter = QLabel(self.originalSeismicWidget)
        self.labelBeforFilter.setObjectName(u"labelBeforFilter")

        self.verticalLayout_9.addWidget(self.labelBeforFilter)


        self.horizontalLayout.addWidget(self.originalSeismicWidget)

        self.filteredSeismicWidget = QWidget(self.groupSeismic)
        self.filteredSeismicWidget.setObjectName(u"filteredSeismicWidget")
        self.filteredSeismicWidget.setMinimumSize(QSize(260, 0))
        self.filteredSeismicLayout = QVBoxLayout(self.filteredSeismicWidget)
        self.filteredSeismicLayout.setObjectName(u"filteredSeismicLayout")
        self.labelAfterFilter = QLabel(self.filteredSeismicWidget)
        self.labelAfterFilter.setObjectName(u"labelAfterFilter")

        self.filteredSeismicLayout.addWidget(self.labelAfterFilter)


        self.horizontalLayout.addWidget(self.filteredSeismicWidget)


        self.verticalLayout_6.addLayout(self.horizontalLayout)

        self.cmbColorMap = QComboBox(self.groupSeismic)
        self.cmbColorMap.addItem("")
        self.cmbColorMap.addItem("")
        self.cmbColorMap.setObjectName(u"cmbColorMap")

        self.verticalLayout_6.addWidget(self.cmbColorMap)


        self.horizontalLayout_4.addLayout(self.verticalLayout_6)


        self.verticalLayout_5.addWidget(self.groupSeismic)

        self.groupFrequencyResponse = QGroupBox(self.visualizationPanel)
        self.groupFrequencyResponse.setObjectName(u"groupFrequencyResponse")
        self.verticalLayout_8 = QHBoxLayout(self.groupFrequencyResponse)
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.verticalLayout_8.setSpacing(6)
        self.frequencyResponseWidget = QWidget(self.groupFrequencyResponse)
        self.frequencyResponseWidget.setObjectName(u"frequencyResponseWidget")
        self.verticalLayout = QVBoxLayout(self.frequencyResponseWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setSpacing(6)
        self.verticalLayout.setContentsMargins(12, 3, 12, 14)
        self.lblFrequencyTitle = QLabel(self.frequencyResponseWidget)
        self.lblFrequencyTitle.setObjectName(u"lblFrequencyTitle")
        self.lblFrequencyTitle.setMinimumSize(QSize(0, 24))
        self.lblFrequencyTitle.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.verticalLayout.addWidget(self.lblFrequencyTitle)


        self.verticalLayout_8.addWidget(self.frequencyResponseWidget)

        self.histogramHost = QWidget(self.groupFrequencyResponse)
        self.histogramHost.setObjectName(u"histogramHost")
        self.histogramHost.setMinimumSize(QSize(280, 0))
        self.histogramHostLayout = QVBoxLayout(self.histogramHost)
        self.histogramHostLayout.setObjectName(u"histogramHostLayout")
        self.histogramHostLayout.setSpacing(6)
        self.histogramHostLayout.setContentsMargins(12, 3, 12, 14)
        self.histogramHeaderLayout = QHBoxLayout()
        self.histogramHeaderLayout.setObjectName(u"histogramHeaderLayout")
        self.histogramHeaderLayout.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel(self.histogramHost)
        self.label.setObjectName(u"label")

        self.histogramHeaderLayout.addWidget(self.label)

        self.histogramHeaderSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.histogramHeaderLayout.addItem(self.histogramHeaderSpacer)

        self.btnResetAmplitudeRange = QPushButton(self.histogramHost)
        self.btnResetAmplitudeRange.setObjectName(u"btnResetAmplitudeRange")
        self.btnResetAmplitudeRange.setMinimumSize(QSize(0, 24))
        self.histogramHeaderLayout.addWidget(self.btnResetAmplitudeRange)

        self.histogramHostLayout.addLayout(self.histogramHeaderLayout)

        self.verticalLayout_8.addWidget(self.histogramHost)


        self.verticalLayout_5.addWidget(self.groupFrequencyResponse)


        self.horizontalLayout_2.addWidget(self.visualizationPanel)


        self.horizontalLayout_3.addLayout(self.horizontalLayout_2)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1320, 33))
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        """Назначает текстовые подписи и подсказки элементам интерфейса с помощью механизма перевода Qt."""
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"Seismic Frequency Filter", None))
        self.groupInput.setTitle(QCoreApplication.translate("MainWindow", u"\u0418\u0441\u0445\u043e\u0434\u043d\u044b\u0435 \u0434\u0430\u043d\u043d\u044b\u0435", None))
        self.btnLoadSegy.setText(QCoreApplication.translate("MainWindow", u"\u041e\u0442\u043a\u0440\u044b\u0442\u044c SEG-Y", None))
        self.lblFileName.setText(QCoreApplication.translate("MainWindow", u"\u0424\u0430\u0439\u043b \u043d\u0435 \u0432\u044b\u0431\u0440\u0430\u043d", None))
        self.btnSaveSegy.setText(QCoreApplication.translate("MainWindow", u"Сохранить обработанный SEG-Y", None))
        self.btnCloseSegy.setText(QCoreApplication.translate("MainWindow", u"Закрыть файл", None))
        self.groupAdjust.setTitle(QCoreApplication.translate("MainWindow", u"\u041f\u0430\u0440\u0430\u043c\u0435\u0442\u0440\u044b \u0444\u0438\u043b\u044c\u0442\u0440\u0430\u0446\u0438\u0438", None))
        self.cmbFilterType.setItemText(0, QCoreApplication.translate("MainWindow", u"High-Pass (\u0412\u044b\u0441\u043e\u043a\u043e\u0447\u0430\u0441\u0442\u043e\u0442\u043d\u044b\u0439)", None))
        self.cmbFilterType.setItemText(1, QCoreApplication.translate("MainWindow", u"Low-Pass (\u041d\u0438\u0437\u043a\u043e\u0447\u0430\u0441\u0442\u043e\u0442\u043d\u044b\u0439)", None))
        self.cmbFilterType.setItemText(2, QCoreApplication.translate("MainWindow", u"Band-Pass (\u041f\u043e\u043b\u043e\u0441\u043e\u0432\u043e\u0439)", None))

        self.cmbFilterType.setCurrentText(QCoreApplication.translate("MainWindow", u"High-Pass (\u0412\u044b\u0441\u043e\u043a\u043e\u0447\u0430\u0441\u0442\u043e\u0442\u043d\u044b\u0439)", None))
        self.lblLowFreq.setText(QCoreApplication.translate("MainWindow", u"\u041d\u0438\u0436\u043d\u044f\u044f \u0447\u0430\u0441\u0442\u043e\u0442\u0430 (\u0413\u0446)", None))
        self.lblHighFreq.setText(QCoreApplication.translate("MainWindow", u"\u0412\u0435\u0440\u0445\u043d\u044f\u044f \u0447\u0430\u0441\u0442\u043e\u0442\u0430 (\u0413\u0446)", None))
        self.lblOrder.setText(QCoreApplication.translate("MainWindow", u"\u041f\u043e\u0440\u044f\u0434\u043e\u043a \u0444\u0438\u043b\u044c\u0442\u0440\u0430", None))
        self.btnApplyFilter.setText(QCoreApplication.translate("MainWindow", u"\u041f\u0440\u0438\u043c\u0435\u043d\u0438\u0442\u044c \u0444\u0438\u043b\u044c\u0442\u0440", None))
        self.btnResetFilterSettings.setText(QCoreApplication.translate("MainWindow", u"Сбросить настройки", None))
        self.btnResetFilterSettings.setToolTip(QCoreApplication.translate("MainWindow", u"Вернуть частоты и порядок фильтра к программным значениям по умолчанию", None))
        self.btnResetAmplitudeRange.setText(QCoreApplication.translate("MainWindow", u"↺", None))
        self.btnResetAmplitudeRange.setToolTip(QCoreApplication.translate("MainWindow", u"Вернуть исходный диапазон отображения амплитуд", None))
        self.groupSeismic.setTitle("")
        self.labelBeforFilter.setText(QCoreApplication.translate("MainWindow", u"\u0418\u0441\u0445\u043e\u0434\u043d\u044b\u0439 \u0440\u0430\u0437\u0440\u0435\u0437 \u0441\u043e \u0448\u0442\u043e\u0440\u043a\u043e\u0439 \u0441\u0440\u0430\u0432\u043d\u0435\u043d\u0438\u044f", None))
        self.labelAfterFilter.setText(QCoreApplication.translate("MainWindow", u"\u041f\u043e\u0441\u043b\u0435 \u0444\u0438\u043b\u044c\u0442\u0440\u0430\u0446\u0438\u0438", None))
        self.cmbColorMap.setItemText(0, QCoreApplication.translate("MainWindow", u"Seismic", None))
        self.cmbColorMap.setItemText(1, QCoreApplication.translate("MainWindow", u"Gray", None))

        self.groupFrequencyResponse.setTitle("")
        self.lblFrequencyTitle.setText(QCoreApplication.translate("MainWindow", u"\u0410\u043c\u043f\u043b\u0438\u0442\u0443\u0434\u043d\u043e-\u0447\u0430\u0441\u0442\u043e\u0442\u043d\u0430\u044f \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0430", None))
        self.label.setText(QCoreApplication.translate("MainWindow", u"\u0410\u043c\u043f\u043b\u0438\u0442\u0443\u0434\u043d\u044b\u0439 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b", None))
    # retranslateUi

