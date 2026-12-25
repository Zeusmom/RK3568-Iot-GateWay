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
class QProgressBar;
class QSpinBox;
class QStackedWidget;
class QTableWidget;
class QTimer;
class QVBoxLayout;

/**
 * 左侧导航 + 六个页面：
 *   主页  数据曲线（温度/湿度/光照/气压/外部探头 + 时间窗 + Y 轴步长）
 *   状态  链路逐段监控（STM32 → 网口 → 网关 → MQTT → 云端 → 浏览器）
 *   控制  向下位机下发 LED / 蜂鸣器 / 上报周期
 *   事件  当前告警 + 阈值规则编辑 + 历史事件
 *   系统  本机 CPU / 内存 / 磁盘 / 温度 / 运行时长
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
    QWidget *buildSystemPage();
    QWidget *buildDevicePage();
    void updateDevice(const QJsonObject &device);
    QVector<QLabel *> m_deviceRows;
    QProgressBar *m_heap = nullptr;
    QProgressBar *m_lv = nullptr;
    QTimer *m_deviceTimeout = nullptr;

    void setWindowMinutes(int minutes);
    void setDivisions(int n);
    void updateSystemInfo();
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
    int m_divisions = 4;        // Y 轴目标格数：4 自动 / 8 细 / 6 中 / 2 粗
    bool m_wsOnline = false;
    bool m_dark = false;        // 主题：true 深色 / false 浅色；首次启动默认浅色

    QVector<QLabel *> m_sysValues;   // 系统页：CPU/内存/磁盘/温度/时长/负载
    QVector<QLabel *> m_sysHints;
    QTimer *m_sysTimer = nullptr;
};
