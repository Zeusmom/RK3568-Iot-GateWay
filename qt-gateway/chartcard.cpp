#include "chartcard.h"

#include <QDateTime>
#include <QHBoxLayout>
#include <QLabel>
#include <QVBoxLayout>
#include <cmath>

QT_CHARTS_USE_NAMESPACE

ChartCard::ChartCard(const QString &title, const QString &unit, int decimals,
                     const QColor &color, Getter getter, QWidget *parent)
    : QWidget(parent), m_title(title), m_unit(unit), m_decimals(decimals), m_get(std::move(getter))
{
    auto *outer = new QVBoxLayout(this);
    outer->setContentsMargins(12, 10, 12, 8);
    outer->setSpacing(4);

    auto *head = new QHBoxLayout;
    auto *name = new QLabel(title, this);
    name->setStyleSheet(QStringLiteral("color:#7d8ba6;font-size:12px;"));
    m_value = new QLabel(QStringLiteral("--"), this);
    m_value->setStyleSheet(QStringLiteral("color:#e6eefc;font-size:24px;font-weight:600;"));
    m_value->setAlignment(Qt::AlignRight | Qt::AlignVCenter);
    head->addWidget(name);
    head->addStretch(1);
    head->addWidget(m_value);
    outer->addLayout(head);

    m_series = new QLineSeries(this);
    QPen pen(color);
    pen.setWidthF(1.8);
    m_series->setPen(pen);

    m_chart = new QChart;
    m_chart->addSeries(m_series);
    m_chart->legend()->hide();
    m_chart->setBackgroundVisible(false);
    m_chart->setMargins(QMargins(0, 0, 0, 0));
    m_chart->setAnimationOptions(QChart::NoAnimation);

    m_axisX = new QDateTimeAxis;
    m_axisX->setFormat(QStringLiteral("hh:mm:ss"));
    m_axisX->setTickCount(4);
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

    refreshAxes();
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
    const double margin = (mx - mn) * 0.12;
    const double lo = mn - margin;
    const double hi = mx + margin;
    m_axisY->setRange(lo, hi);

    // 量程很小时（例如温度只在 6.0~6.2 波动），固定 1 位小数会出现 6.2/6.2/6.1 这种重复刻度，
    // 所以按量程自动加小数位，保证刻度可区分。
    const double span = hi - lo;
    int need = 0;
    if (span > 0)
        need = int(std::ceil(-std::log10(span / 4.0)));
    const int decimals = qBound(m_decimals, need, 3);
    m_axisY->setLabelFormat(QStringLiteral("%.") + QString::number(decimals) + QStringLiteral("f"));
}
