QT += widgets charts network websockets
CONFIG += c++17
TEMPLATE = app
TARGET = qt-gateway

SOURCES += main.cpp mainwindow.cpp chartcard.cpp apiclient.cpp
HEADERS += mainwindow.h chartcard.h apiclient.h sample.h
