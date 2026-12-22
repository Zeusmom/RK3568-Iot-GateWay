#include "mainwindow.h"

#include <QDateTime>
#include <QGridLayout>
#include <QHBoxLayout>
#include <QLabel>
#include <QPushButton>
#include <QStyle>
#include <QVBoxLayout>

#include "apiclient.h"
#include "chartcard.h"

namespace {
const char *kBaseUrl = "http://127.0.0.1:8000";

const QString kStyle = QStringLiteral(
    "QMainWindow, QWidget#central { background:#070c16; }"
    "QPushButton { background:#121d31; color:#e6eefc; border:1px solid #1d2a44;"
    "  border-radius:8px; padding:6px 13px; font-size:13px; }"
    "QPushButton:hover { border-color:#22d3ee; color:#22d3ee; }"
    "QPushButton[active=\"true\"] { border-color:#22d3ee; color:#22d3ee; }"
    "QLabel#title { color:#e6eefc; font-size:17px; font-weight:600; }"
    "QLabel#sub { color:#7d8ba6; font-size:11px; }"
    "QLabel#status { color:#7d8ba6; font-size:12px; }"
    "QFrame#card { background:#0e1626; border:1px solid #1d2a44; border-radius:12px; }");
}  // namespace

MainWindow::MainWindow(QWidget *parent) : QMainWindow(parent)
{
    setWindowTitle(QStringLiteral("STM32 + ARM Linux 异构数据采集与监控终端（Qt）"));
    setStyleSheet(kStyle);
    resize(1200, 760);

    auto *central = new QWidget(this);
    central->setObjectName(QStringLiteral("central"));
    auto *root = new QVBoxLayout(central);
    root->setContentsMargins(16, 12, 16, 12);
    root->setSpacing(10);

    root->addWidget(buildHeader());

    auto *grid = new QGridLayout;
    grid->setSpacing(10);

    struct Def {
        const char *title;
        const char *unit;
        int dec;
        const char *color;
        double Sample::*field;
    };
    const Def defs[] = {
        {"温度", "°C", 1, "#22d3ee", &Sample::temp},
        {"湿度", "%RH", 1, "#38bdf8", &Sample::humi},
        {"光照强度", "lx", 0, "#fbbf24", &Sample::lux},
        {"大气压", "hPa", 1, "#a78bfa", &Sample::press},
        {"紫外线指数", "", 1, "#fb7185", &Sample::uv},
        {"外部探头", "°C", 1, "#34d399", &Sample::temp_ext},
    };

    int row = 0, col = 0;
    for (const Def &d : defs) {
        auto *card = new ChartCard(QString::fromUtf8(d.title), QString::fromUtf8(d.unit), d.dec,
                                   QColor(QLatin1String(d.color)),
                                   [d](const Sample &s) { return s.*(d.field); }, central);
        card->setObjectName(QStringLiteral("card"));
        grid->addWidget(card, row, col);
        m_cards.append(card);
        if (++col == 3) { col = 0; ++row; }
    }
    root->addLayout(grid, 1);

    setCentralWidget(central);

    m_api = new ApiClient(this);
    connect(m_api, &ApiClient::historyReady, this, &MainWindow::onHistory);
    connect(m_api, &ApiClient::sampleReady, this, &MainWindow::onSample);
    connect(m_api, &ApiClient::connectedChanged, this, &MainWindow::onConnected);
    connect(m_api, &ApiClient::notice, this, &MainWindow::onNotice);
    m_api->start(QLatin1String(kBaseUrl));
    m_api->requestHistory(m_windowMin);
}

QWidget *MainWindow::buildHeader()
{
    auto *bar = new QWidget(this);
    auto *lay = new QHBoxLayout(bar);
    lay->setContentsMargins(0, 0, 0, 0);
    lay->setSpacing(10);

    auto *texts = new QVBoxLayout;
    texts->setSpacing(1);
    auto *title = new QLabel(QStringLiteral("STM32 + ARM Linux 异构数据采集与监控终端"), bar);
    title->setObjectName(QStringLiteral("title"));
    auto *sub = new QLabel(QStringLiteral("STM32F407 采集 · ESP8266 上行 · RK3568 边缘网关 · Qt 显示端"),
                           bar);
    sub->setObjectName(QStringLiteral("sub"));
    texts->addWidget(title);
    texts->addWidget(sub);
    lay->addLayout(texts);
    lay->addStretch(1);

    auto *winLabel = new QLabel(QStringLiteral("时间窗"), bar);
    winLabel->setObjectName(QStringLiteral("sub"));
    lay->addWidget(winLabel);

    const int wins[] = {5, 30, 120};
    const char *names[] = {"5 分钟", "30 分钟", "2 小时"};
    for (int i = 0; i < 3; ++i) {
        auto *btn = new QPushButton(QString::fromUtf8(names[i]), bar);
        const int minutes = wins[i];
        btn->setProperty("active", minutes == m_windowMin);
        connect(btn, &QPushButton::clicked, this, [this, minutes]() { setWindowMinutes(minutes); });
        lay->addWidget(btn);
        m_winButtons.append(btn);
    }

    m_status = new QLabel(QStringLiteral("连接中…"), bar);
    m_status->setObjectName(QStringLiteral("status"));
    lay->addWidget(m_status);

    return bar;
}

void MainWindow::setWindowMinutes(int minutes)
{
    m_windowMin = minutes;
    for (QPushButton *b : m_winButtons) {
        const bool active = b->text().startsWith(QString::number(minutes)) ||
                            (minutes == 120 && b->text().startsWith(QStringLiteral("2")));
        b->setProperty("active", active);
        b->style()->unpolish(b);
        b->style()->polish(b);
    }
    for (ChartCard *c : m_cards)
        c->setWindowMinutes(minutes);
    m_api->requestHistory(minutes);
}

void MainWindow::onHistory(const QVector<Sample> &points)
{
    for (ChartCard *c : m_cards)
        c->clear();
    for (const Sample &s : points) {
        for (ChartCard *c : m_cards)
            c->append(s);
    }
    if (!m_cards.isEmpty()) {
        qInfo("[HIST] got %d points, series has %d, first ts=%.0f last ts=%.0f, window=%d min",
              points.size(), m_cards.first()->count(),
              points.isEmpty() ? 0.0 : points.first().ts,
              points.isEmpty() ? 0.0 : points.last().ts,
              m_windowMin);
    }
}

void MainWindow::onSample(const Sample &s)
{
    for (ChartCard *c : m_cards)
        c->append(s);
    m_status->setText(QStringLiteral("实时 · 帧 %1 · %2")
                          .arg(s.seq)
                          .arg(QDateTime::currentDateTime().toString(QStringLiteral("hh:mm:ss"))));
}

void MainWindow::onConnected(bool online)
{
    m_status->setText(online ? QStringLiteral("实时在线") : QStringLiteral("连接断开"));
}

void MainWindow::onNotice(const QString &text)
{
    m_status->setText(text);
}
