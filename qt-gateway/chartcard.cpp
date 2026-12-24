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
    m_axisX->setTickCount(5);          // 4 列：每格 = 时间窗的 1/4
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
    if (appendPoint(s)) {
        trimSeries();
        refreshAxes();
    }
}

void ChartCard::appendMany(const QVector<Sample> &points)
{
    QVector<QPointF> pts;
    pts.reserve(points.size());
    for (const Sample &s : points) {
        const double v = m_get(s);
        if (std::isnan(v) || s.ts <= 0)
            continue;
        m_value->setText(QString::number(v, 'f', m_decimals) +
                         (m_unit.isEmpty() ? QString() : QStringLiteral(" ") + m_unit));
        pts.append(QPointF(qreal(s.ts * 1000.0), v));
    }

    // 历史一次可能上千点，逐点 append 会触发 O(n²) 重排把界面卡死，
    // 这里先抽样到 ~800 点再一次性 replace()。
    const int kMax = 800;
    if (pts.size() > kMax) {
        const int stride = pts.size() / kMax + 1;
        QVector<QPointF> thinned;
        thinned.reserve(kMax + 1);
        for (int i = 0; i < pts.size(); i += stride)
            thinned.append(pts.at(i));
        if (!thinned.isEmpty() && thinned.last() != pts.last())
            thinned.append(pts.last());
        pts = thinned;
    }
    m_series->replace(pts);
    refreshAxes();
}

bool ChartCard::appendPoint(const Sample &s)
{
    const double v = m_get(s);
    if (std::isnan(v) || s.ts <= 0)
        return false;

    m_value->setText(QString::number(v, 'f', m_decimals) +
                     (m_unit.isEmpty() ? QString() : QStringLiteral(" ") + m_unit));
    m_series->append(qreal(s.ts * 1000.0), v);
    return true;
}

void ChartCard::trimSeries()
{
    // 超出时间窗的点裁掉，避免曲线无限增长把内存吃满
    const qint64 cutoff = QDateTime::currentMSecsSinceEpoch() - m_windowMin * 60000LL;
    int drop = 0;
    const auto pts = m_series->pointsVector();
    while (drop < pts.size() && pts.at(drop).x() < cutoff)
        ++drop;
    if (drop > 0)
        m_series->removePoints(0, drop);
}

void ChartCard::setWindowMinutes(int minutes)
{
    m_windowMin = qMax(1, minutes);
    trimSeries();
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

void ChartCard::setDivisions(int n)
{
    m_divisions = qBound(2, n, 8);
    refreshAxes();
}

void ChartCard::setStep(double step)
{
    m_step = step > 0 ? step : 0.0;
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

    // Y 轴一格代表多少：按这张卡自己的数据量程 / 目标格数算，再做 1/2/5 归一化。
    // 这样温度（量程 0.04）与光强（量程 9800）各自都能得到合理的格宽，与单位无关。
    double step = (m_step > 0) ? m_step : niceStep((mx - mn) / double(m_divisions));
    double lo = std::floor(mn / step) * step;
    double hi = std::ceil(mx / step) * step;
    if (hi - lo < step * 3.0)  // 至少 4 条刻度（3 格）
        hi = lo + step * 3.0;

    int ticks = int(std::round((hi - lo) / step)) + 1;
    // 卡片高度只有 ~110px，刻度超过 6 条标签就会互相重叠
    ticks = qBound(4, ticks, 6);
    m_axisY->setTickCount(ticks);
    m_axisY->setRange(lo, hi);

    // 小数位由步长决定：步长 1 → 0 位，0.1 → 1 位，0.05 → 2 位
    int decimals = 0;
    if (step < 1.0)
        decimals = int(std::ceil(-std::log10(step) - 1e-9));
    decimals = qBound(0, decimals, 3);
    m_axisY->setLabelFormat(QStringLiteral("%.") + QString::number(decimals) + QStringLiteral("f"));
}
