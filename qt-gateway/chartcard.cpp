#include "chartcard.h"

#include <QDateTime>
#include <QHBoxLayout>
#include <QLabel>
#include <QVBoxLayout>
#include <cmath>

QT_CHARTS_USE_NAMESPACE

namespace {

// 把任意步长归整成 1/2/5×10^n，Y 轴刻度才会落在“整齐”的数上
double niceStep(double raw)
{
    if (!(raw > 0))
        return 1.0;
    const double e = std::floor(std::log10(raw));
    const double base = std::pow(10.0, e);
    const double f = raw / base;
    double nf = 10.0;
    if (f <= 1.0)
        nf = 1.0;
    else if (f <= 2.0)
        nf = 2.0;
    else if (f <= 5.0)
        nf = 5.0;
    return nf * base;
}

}  // namespace

ChartCard::ChartCard(const QString &title, const QString &unit, int decimals,
                     const QColor &color, Getter getter, QWidget *parent)
    : QWidget(parent), m_title(title), m_unit(unit), m_decimals(decimals), m_color(color),
      m_get(std::move(getter))
{
    auto *outer = new QVBoxLayout(this);
    outer->setContentsMargins(12, 10, 12, 8);
    outer->setSpacing(4);

    auto *head = new QHBoxLayout;
    m_name = new QLabel(title, this);
    m_value = new QLabel(QStringLiteral("--"), this);
    m_value->setAlignment(Qt::AlignRight | Qt::AlignVCenter);
    head->addWidget(m_name);
    head->addStretch(1);
    head->addWidget(m_value);
    outer->addLayout(head);

    m_series = new QLineSeries(this);

    m_chart = new QChart;
    m_chart->addSeries(m_series);
    m_chart->legend()->hide();
    m_chart->setBackgroundVisible(false);
    m_chart->setMargins(QMargins(0, 0, 0, 0));
    m_chart->setAnimationOptions(QChart::NoAnimation);

    m_axisX = new QDateTimeAxis;
    m_axisX->setFormat(QStringLiteral("hh:mm"));
    m_axisX->setTickCount(3);
    m_axisX->setLabelsColor(QColor("#7d8ba6"));
    m_axisX->setGridLineColor(QColor("#1d2a44"));
    m_axisX->setLineVisible(false);

    m_axisY = new QValueAxis;
    m_axisY->setLabelsColor(QColor("#7d8ba6"));
    m_axisY->setGridLineColor(QColor("#1d2a44"));
    m_axisY->setLineVisible(false);
    m_axisY->setRange(0, 1);

    m_chart->addAxis(m_axisX, Qt::AlignBottom);
    m_chart->addAxis(m_axisY, Qt::AlignLeft);
    m_series->attachAxis(m_axisX);
    m_series->attachAxis(m_axisY);

    m_view = new QChartView(m_chart, this);
    m_view->setRenderHint(QPainter::Antialiasing);
    m_view->setStyleSheet(QStringLiteral("background:transparent;"));
    m_view->setMinimumHeight(96);
    outer->addWidget(m_view, 1);

    applyTheme(m_dark);
    refreshAxes();
}

void ChartCard::applyTheme(bool dark)
{
    m_dark = dark;
    const QString label = dark ? QStringLiteral("#7d8ba6") : QStringLiteral("#6b7c96");
    const QString grid = dark ? QStringLiteral("#1d2a44") : QStringLiteral("#dde5f0");
    const QString text = dark ? QStringLiteral("#e6eefc") : QStringLiteral("#12203a");

    if (m_name)
        m_name->setStyleSheet(QStringLiteral("color:%1;font-size:12px;").arg(label));
    if (m_value)
        m_value->setStyleSheet(
            QStringLiteral("color:%1;font-size:24px;font-weight:600;").arg(text));

    m_axisX->setLabelsColor(QColor(label));
    m_axisX->setGridLineColor(QColor(grid));
    m_axisY->setLabelsColor(QColor(label));
    m_axisY->setGridLineColor(QColor(grid));

    // 浅色背景下亮色曲线对比度不足，压暗一档
    QPen pen(dark ? m_color : m_color.darker(135));
    pen.setWidthF(1.8);
    m_series->setPen(pen);
}

void ChartCard::append(const Sample &s)
{
    const double v = m_get(s);
    if (std::isnan(v) || s.ts <= 0)
        return;

    m_value->setText(QString::number(v, 'f', m_decimals) +
                     (m_unit.isEmpty() ? QString() : QStringLiteral(" ") + m_unit));

    const qreal x = s.ts * 1000.0;
    m_series->append(x, v);

    // 超出时间窗的点裁掉，避免曲线无限增长把内存吃满
    const qint64 cutoff = QDateTime::currentMSecsSinceEpoch() - m_windowMin * 60000LL;
    int drop = 0;
    const auto pts = m_series->pointsVector();
    while (drop < pts.size() && pts.at(drop).x() < cutoff)
        ++drop;
    if (drop > 0)
        m_series->removePoints(0, drop);

    refreshAxes();
}

void ChartCard::setWindowMinutes(int minutes)
{
    m_windowMin = qMax(1, minutes);
    const qint64 cutoff = QDateTime::currentMSecsSinceEpoch() - m_windowMin * 60000LL;
    int drop = 0;
    const auto pts = m_series->pointsVector();
    while (drop < pts.size() && pts.at(drop).x() < cutoff)
        ++drop;
    if (drop > 0)
        m_series->removePoints(0, drop);
    refreshAxes();
}

void ChartCard::clear()
{
    m_series->clear();
    m_value->setText(QStringLiteral("--"));
    refreshAxes();
}

int ChartCard::count() const
{
    return m_series->count();
}

void ChartCard::setPrecision(int decimals)
{
    m_precision = decimals;
    refreshAxes();
}

void ChartCard::refreshAxes()
{
    const qint64 now = QDateTime::currentMSecsSinceEpoch();
    m_axisX->setRange(QDateTime::fromMSecsSinceEpoch(now - m_windowMin * 60000LL),
                      QDateTime::fromMSecsSinceEpoch(now));

    const auto pts = m_series->pointsVector();
    double mn = 0, mx = 1;
    if (!pts.isEmpty()) {
        mn = mx = pts.first().y();
        for (const QPointF &p : pts) {
            mn = qMin(mn, p.y());
            mx = qMax(mx, p.y());
        }
    }
    if (mx - mn < 1e-6) {
        mn -= 0.5;
        mx += 0.5;
    }

    // Y 轴刻度改成“整齐步长”：先按数据量程选一个 1/2/5×10^n 的步长，
    // 再把上下界对齐到步长整数倍，这样不会出现 6.22/6.16/6.10 这种过细的刻度。
    double step = niceStep((mx - mn) / 3.0);
    if (m_precision >= 0) {
        // 用户指定了小数位，步长不能细于该精度能表达的最小间隔
        const double minStep = std::pow(10.0, -m_precision);
        if (step < minStep)
            step = niceStep(minStep);
    }
    double lo = std::floor(mn / step) * step;
    double hi = std::ceil(mx / step) * step;
    if (hi - lo < step * 2.0)  // 至少留 3 条刻度
        hi = lo + step * 2.0;

    int ticks = int(std::round((hi - lo) / step)) + 1;
    ticks = qBound(3, ticks, 6);
    m_axisY->setTickCount(ticks);
    m_axisY->setRange(lo, hi);

    int decimals = m_precision;
    if (decimals < 0) {
        // 自适应：由步长决定需要几位小数（步长 0.1 → 1 位，1 → 0 位）
        decimals = step >= 1.0 ? 0 : int(std::ceil(-std::log10(step) - 1e-9));
        decimals = qBound(0, decimals, 3);
    }
    m_axisY->setLabelFormat(QStringLiteral("%.") + QString::number(decimals) + QStringLiteral("f"));
}
