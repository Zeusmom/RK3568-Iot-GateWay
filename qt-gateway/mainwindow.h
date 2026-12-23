#pragma once

#include <QJsonArray>
#include <QJsonObject>
#include <QMainWindow>
#include <QVector>

#include "sample.h"

class ApiClient;
class ChartCard;
class QCheckBox;
class QDoubleSpinBox;
class QLabel;
class QLineEdit;
class QListWidget;
class QPushButton;
class QSpinBox;
class QStackedWidget;
class QTableWidget;
class QVBoxLayout;

/**
 * 左侧导航 + 四个页面：
 *   主页  数据曲线（6 指标 + 时间窗 + 精度）
 *   状态  链路逐段监控（STM32 → ESP8266 → 网关 → MQTT → 云端 → 浏览器）
 *   控制  向下位机下发 LED / 蜂鸣器 / 上报周期
 *   事件  当前告警 + 阈值规则编辑 + 历史事件
 * 业务逻辑全部在 Python 网关，这里只做显示与交互。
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
    void onStatus(const QJsonObject &status);
    void onAlarm(const QJsonObject &alarm);
    void onEvents(const QJsonArray &events, int total);
    void onNavChanged(int index);
    void saveRules();
    void toggleTheme();

private:
    QWidget *buildSidebar();
    QWidget *buildHomePage();
    QWidget *buildStatusPage();
    QWidget *buildControlPage();
    QWidget *buildEventPage();

    void setWindowMinutes(int minutes);
    void setPrecision(int decimals);
    void applyTheme();
    void rebuildRuleEditor(const QJsonObject &alarm);
    void refreshNavBadge(int activeAlarms);

    struct SegRow {
        QLabel *dot = nullptr;
        QLabel *detail = nullptr;
    };
    struct RuleEdit {
        QString key;
        QLineEdit *lo = nullptr;
        QLineEdit *hi = nullptr;
        QCheckBox *on = nullptr;
    };

    ApiClient *m_api = nullptr;
    QListWidget *m_nav = nullptr;
    QStackedWidget *m_stack = nullptr;

    QVector<ChartCard *> m_cards;
    QVector<QPushButton *> m_winButtons;
    QVector<QPushButton *> m_precButtons;

    QVector<SegRow> m_segs;
    QLabel *m_summary = nullptr;
    QLabel *m_hint = nullptr;
    QPushButton *m_themeBtn = nullptr;

    QLabel *m_ctrlState = nullptr;

    QLabel *m_banner = nullptr;
    QVBoxLayout *m_ruleBox = nullptr;
    QSpinBox *m_hold = nullptr;
    QTableWidget *m_evTable = nullptr;
    QLabel *m_evTotal = nullptr;
    QVector<RuleEdit> m_ruleEdits;

    int m_windowMin = 30;
    int m_precision = -1;
    bool m_wsOnline = false;
    bool m_dark = true;         // 主题：true 深色 / false 浅色
};
