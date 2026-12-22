#pragma once

#include <QMainWindow>
#include <QVector>

#include "sample.h"

class ApiClient;
class ChartCard;
class QLabel;
class QPushButton;

/**
 * M1 只读版主窗口：标题栏 + 6 个指标卡片（3×2）。
 * 数据全部来自现有 Python 网关（HTTP 历史 + WebSocket 实时），Qt 侧不做业务判断。
 */
class MainWindow : public QMainWindow {
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);

private slots:
    void onHistory(const QVector<Sample> &points);
    void onSample(const Sample &s);
    void onConnected(bool online);
    void onNotice(const QString &text);

private:
    QWidget *buildHeader();
    void setWindowMinutes(int minutes);

    ApiClient *m_api = nullptr;
    QVector<ChartCard *> m_cards;
    QLabel *m_status = nullptr;
    QVector<QPushButton *> m_winButtons;
    int m_windowMin = 30;
};
