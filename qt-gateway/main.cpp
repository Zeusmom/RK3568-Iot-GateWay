#include <QApplication>

#include "mainwindow.h"

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("qt-gateway"));

    MainWindow win;
    win.showMaximized();      // 板子屏幕 1024×768，写死 1200 宽会被截断
    return app.exec();
}
