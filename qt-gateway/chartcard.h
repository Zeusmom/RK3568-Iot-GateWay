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
    void appendMany(const QVector<Sample> &points);   // 批量灌历史：只在末尾刷新一次坐标轴
    void setWindowMinutes(int minutes);
    void setStep(double step);            // 保留接口但不再用于 UI：>0 时按绝对步长
    void setDivisions(int n);             // Y 轴分几格（2 粗 / 4 自动 / 6 中 / 8 细）
    void applyTheme(bool dark);           // 切换深/浅配色（坐标轴、网格、曲线）
    void clear();
    QString title() const { return m_title; }
    int count() const;

private:
    void refreshAxes();
    bool appendPoint(const Sample &s);    // 追加一个点，不触发重排
    void trimSeries();

    QString m_title;
    QString m_unit;
    int m_decimals;
    double m_step = 0.0;
    int m_divisions = 4;      // 目标格数，步长由各自量程 / 格数算出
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
