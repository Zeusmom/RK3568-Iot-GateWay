#pragma once

#include <QColor>
#include <QWidget>
#include <functional>

#include <QtCharts/QChart>
#include <QtCharts/QChartView>
#include <QtCharts/QChartGlobal>
#include <QtCharts/QDateTimeAxis>
#include <QtCharts/QLineSeries>
#include <QtCharts/QValueAxis>

QT_CHARTS_USE_NAMESPACE

#include "sample.h"

QT_BEGIN_NAMESPACE
class QLabel;
QT_END_NAMESPACE

/**
 * 单个指标卡片：标题 + 当前值 + 时序曲线（QtCharts 的 QLineSeries）。
 */
class ChartCard : public QWidget {
    Q_OBJECT
public:
    using Getter = std::function<double(const Sample &)>;

    ChartCard(const QString &title, const QString &unit, int decimals,
              const QColor &color, Getter getter, QWidget *parent = nullptr);

    void append(const Sample &s);
    void setWindowMinutes(int minutes);
    void setPrecision(int decimals);      // -1 = 按量程自适应，0~3 = 固定小数位
    void applyTheme(bool dark);           // 切换深/浅配色（坐标轴、网格、曲线）
    void clear();
    QString title() const { return m_title; }
    int count() const;

private:
    void refreshAxes();

    QString m_title;
    QString m_unit;
    int m_decimals;
    int m_precision = -1;
    int m_windowMin = 30;
    bool m_dark = true;
    QColor m_color;
    Getter m_get;

    QLabel *m_name = nullptr;
    QLabel *m_value = nullptr;
    QChart *m_chart = nullptr;
    QChartView *m_view = nullptr;
    QLineSeries *m_series = nullptr;
    QDateTimeAxis *m_axisX = nullptr;
    QValueAxis *m_axisY = nullptr;
};
