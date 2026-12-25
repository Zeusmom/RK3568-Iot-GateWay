#include "mainwindow.h"

#include <QCheckBox>
#include <QColor>
#include <QDateTime>
#include <QDoubleSpinBox>
#include <QFile>
#include <QFrame>
#include <QGridLayout>
#include <QProgressBar>
#include <QHBoxLayout>
#include <QHeaderView>
#include <QJsonArray>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QPushButton>
#include <QSpinBox>
#include <QStackedWidget>
#include <QStorageInfo>
#include <QStyle>
#include <QTableWidget>
#include <QTimer>
#include <QVBoxLayout>

#include "apiclient.h"
#include "chartcard.h"

namespace {

const char *kBaseUrl = "http://127.0.0.1:8000";

// 深/浅两套配色，占位符在 styleSheetFor() 里替换
struct Pal {
    const char *bg;
    const char *side;
    const char *panel;
    const char *panel2;
    const char *line;
    const char *text;
    const char *muted;
    const char *dim;
    const char *accent;
    const char *ok;
    const char *bad;
    const char *tableText;
    const char *sel;
};

const Pal kDark = {"#070c16", "#0b1322", "#0e1626", "#121d31", "#1d2a44", "#e6eefc",
                   "#7d8ba6", "#9fb0c9", "#22d3ee", "#34d399", "#f87171", "#dbe6f7",
                   "#132238"};
const Pal kLight = {"#eef2f8", "#ffffff", "#ffffff", "#f6f9fd", "#dde5f0", "#12203a",
                    "#6b7c96", "#4a5a72", "#0891b2", "#10b981", "#dc2626", "#1f2f4a",
                    "#e3f4fa"};

// 有告警时的横幅样式（覆盖全局绿色）
const char *kBannerAlarm =
    "color:#f87171; background:rgba(248,113,113,0.12);"
    "border:1px solid rgba(248,113,113,0.45); border-radius:10px; padding:8px 12px; font-size:13px;";

QString styleSheetFor(bool dark)
{
    const Pal &p = dark ? kDark : kLight;
    QString css = QStringLiteral(
        "QMainWindow, QWidget#root { background:@bg; }"
        "QLabel { color:@text; }"
        "QWidget#side { background:@side; border-right:1px solid @line; }"
        "QListWidget#nav { background:transparent; border:none; outline:none; color:@dim;"
        "  font-size:14px; }"
        "QListWidget#nav::item { padding:11px 16px; border-radius:8px; margin:3px 8px; }"
        "QListWidget#nav::item:selected { background:@sel; color:@accent; }"
        "QListWidget#nav::item:hover { color:@text; }"
        "QPushButton { background:@panel2; color:@text; border:1px solid @line;"
        "  border-radius:8px; padding:6px 14px; font-size:13px; }"
        "QPushButton:hover { border-color:@accent; color:@accent; }"
        "QPushButton[active=\"true\"] { border-color:@accent; color:@accent; }"
        "QLabel#title { color:@text; font-size:17px; font-weight:600; }"
        "QLabel#sub { color:@muted; font-size:11px; }"
        "QLabel#navSub { color:@muted; font-size:11px; padding-left:10px; }"
        "QLabel#muted { color:@muted; font-size:12px; }"
        "QLabel#dim { color:@dim; font-size:12px; }"
        "QLabel#logo { color:@accent; font-size:16px; font-weight:700; padding-left:10px; }"
        "QLabel#h2 { color:@dim; font-size:13px; }"
        "QLabel#segName { color:@text; font-size:13px; }"
        "QLabel#ruleName { color:@tableText; font-size:12px; }"
        "QLabel#value { color:@text; font-size:20px; font-weight:600; }"
        "QLabel#dot { font-size:14px; }"
        "QLabel#dot[up=\"true\"] { color:@ok; }"
        "QLabel#dot[up=\"false\"] { color:@bad; }"
        "QFrame#panel { background:@panel; border:1px solid @line; border-radius:12px; }"
        "QFrame#seg { background:@panel2; border:1px solid @line; border-radius:10px; }"
        "QTableWidget { background:@panel; color:@tableText; border:1px solid @line;"
        "  border-radius:10px; gridline-color:@line; font-size:12px; }"
        "QHeaderView::section { background:@panel2; color:@muted; border:none;"
        "  border-bottom:1px solid @line; padding:6px; font-size:12px; }"
        "QLineEdit, QSpinBox { background:@panel2; color:@text; border:1px solid @line;"
        "  border-radius:6px; padding:4px 7px; font-size:12px; }"
        "QCheckBox { color:@dim; font-size:12px; }"
        "QProgressBar { background:@panel2; color:@text; border:1px solid @line;"
        "  border-radius:4px; text-align:center; }"
        "QProgressBar::chunk { background:@accent; border-radius:3px; }"
        "QLabel#banner { color:@ok; background:@bannerBg;"
        "  border:1px solid @bannerLine; border-radius:10px; padding:8px 12px; font-size:13px; }");
    css.replace(QLatin1String("@bannerBg"),
                dark ? QStringLiteral("rgba(52,211,153,0.10)") : QStringLiteral("rgba(16,185,129,0.10)"));
    css.replace(QLatin1String("@bannerLine"),
                dark ? QStringLiteral("rgba(52,211,153,0.38)") : QStringLiteral("rgba(16,185,129,0.40)"));
    css.replace(QLatin1String("@bg"), QLatin1String(p.bg));
    css.replace(QLatin1String("@side"), QLatin1String(p.side));
    css.replace(QLatin1String("@panel2"), QLatin1String(p.panel2));
    css.replace(QLatin1String("@panel"), QLatin1String(p.panel));
    css.replace(QLatin1String("@line"), QLatin1String(p.line));
    css.replace(QLatin1String("@text"), QLatin1String(p.text));
    css.replace(QLatin1String("@muted"), QLatin1String(p.muted));
    css.replace(QLatin1String("@dim"), QLatin1String(p.dim));
    css.replace(QLatin1String("@accent"), QLatin1String(p.accent));
    css.replace(QLatin1String("@ok"), QLatin1String(p.ok));
    css.replace(QLatin1String("@bad"), QLatin1String(p.bad));
    css.replace(QLatin1String("@tableText"), QLatin1String(p.tableText));
    css.replace(QLatin1String("@sel"), QLatin1String(p.sel));
    return css;
}

QString fmt(const QJsonValue &v, int dec = 1)
{
    if (v.isNull() || v.isUndefined())
        return QStringLiteral("--");
    return QString::number(v.toDouble(), 'f', dec);
}

QLabel *makeDot(QWidget *parent)
{
    auto *dot = new QLabel(QStringLiteral("●"), parent);
    dot->setObjectName(QStringLiteral("dot"));
    dot->setProperty("up", false);
    return dot;
}

void setDot(QLabel *dot, bool up)
{
    if (!dot)
        return;
    dot->setProperty("up", up);
    dot->style()->unpolish(dot);
    dot->style()->polish(dot);
}

}  // namespace

MainWindow::MainWindow(QWidget *parent) : QMainWindow(parent)
{
    setWindowTitle(QStringLiteral("EdgeScope · STM32 + ARM Linux 边缘网关监控"));
    setStyleSheet(styleSheetFor(m_dark));
    resize(1000, 700);  // 兜底尺寸；实际以 showMaximized 为主（板内屏 1024×768）

    auto *root = new QWidget(this);
    root->setObjectName(QStringLiteral("root"));
    auto *lay = new QHBoxLayout(root);
    lay->setContentsMargins(0, 0, 0, 0);
    lay->setSpacing(0);

    lay->addWidget(buildSidebar());

    m_stack = new QStackedWidget(root);
    m_stack->addWidget(buildHomePage());
    m_stack->addWidget(buildStatusPage());
    m_stack->addWidget(buildControlPage());
    m_stack->addWidget(buildEventPage());
    m_stack->addWidget(buildSystemPage());
    m_stack->addWidget(buildDevicePage());
    lay->addWidget(m_stack, 1);

    setCentralWidget(root);

    m_api = new ApiClient(this);
    connect(m_api, &ApiClient::historyReady, this, &MainWindow::onHistory);
    connect(m_api, &ApiClient::sampleReady, this, &MainWindow::onSample);
    connect(m_api, &ApiClient::connectedChanged, this, &MainWindow::onConnected);
    connect(m_api, &ApiClient::notice, this, &MainWindow::onNotice);
    connect(m_api, &ApiClient::statusReady, this, &MainWindow::onStatus);
    connect(m_api, &ApiClient::alarmReady, this, &MainWindow::onAlarm);
    connect(m_api, &ApiClient::eventsReady, this, &MainWindow::onEvents);

    m_api->start(QLatin1String(kBaseUrl));
    m_api->requestHistory(m_windowMin);

    // 链路状态、告警数每 2 秒刷新一次
    auto *poll = new QTimer(this);
    poll->setInterval(2000);
    connect(poll, &QTimer::timeout, m_api, &ApiClient::requestStatus);
    poll->start();
    m_api->requestStatus();

    // 系统页只在切到该页时刷新，避免空转读 /proc
    m_sysTimer = new QTimer(this);
    m_sysTimer->setInterval(1500);
    connect(m_sysTimer, &QTimer::timeout, this, &MainWindow::updateSystemInfo);
}

// ---------------------------------------------------------------- 侧边导航
QWidget *MainWindow::buildSidebar()
{
    auto *side = new QWidget(this);
    side->setObjectName(QStringLiteral("side"));
    side->setFixedWidth(168);

    auto *lay = new QVBoxLayout(side);
    lay->setContentsMargins(8, 14, 8, 12);
    lay->setSpacing(8);

    auto *logo = new QLabel(QStringLiteral("EdgeScope"), side);
    logo->setObjectName(QStringLiteral("logo"));
    lay->addWidget(logo);

    auto *sub = new QLabel(QStringLiteral("STM32 + ARM Linux"), side);
    sub->setObjectName(QStringLiteral("navSub"));
    lay->addWidget(sub);

    m_nav = new QListWidget(side);
    m_nav->setObjectName(QStringLiteral("nav"));
    m_nav->addItem(QStringLiteral("主页"));
    m_nav->addItem(QStringLiteral("状态"));
    m_nav->addItem(QStringLiteral("控制"));
    m_nav->addItem(QStringLiteral("事件"));
    m_nav->addItem(QStringLiteral("系统"));
    m_nav->addItem(QStringLiteral("设备诊断"));
    m_nav->setCurrentRow(0);
    lay->addWidget(m_nav, 1);
    connect(m_nav, &QListWidget::currentRowChanged, this, &MainWindow::onNavChanged);

    m_themeBtn = new QPushButton(m_dark ? QStringLiteral("切换到浅色")
                                        : QStringLiteral("切换到深色"),
                                 side);
    connect(m_themeBtn, &QPushButton::clicked, this, &MainWindow::toggleTheme);
    lay->addWidget(m_themeBtn);

    m_hint = new QLabel(QStringLiteral("连接中…"), side);
    m_hint->setObjectName(QStringLiteral("navSub"));
    m_hint->setWordWrap(true);
    lay->addWidget(m_hint);

    return side;
}

void MainWindow::onNavChanged(int index)
{
    m_stack->setCurrentIndex(index);
    if (index == 1 || index == 2 || index == 5)
        m_api->requestStatus();
    if (index == 3) {
        m_api->requestAlarm();
        m_api->requestEvents(100);
    }
    if (m_sysTimer) {
        if (index == 4) {
            updateSystemInfo();
            m_sysTimer->start();
        } else {
            m_sysTimer->stop();
        }
    }
}

void MainWindow::refreshNavBadge(int activeAlarms)
{
    m_nav->item(3)->setText(activeAlarms > 0
                                ? QStringLiteral("事件  (%1)").arg(activeAlarms)
                                : QStringLiteral("事件"));
}

// ---------------------------------------------------------------- 主页
QWidget *MainWindow::buildHomePage()
{
    auto *page = new QWidget(this);
    auto *lay = new QVBoxLayout(page);
    lay->setContentsMargins(16, 14, 16, 12);
    lay->setSpacing(10);

    auto *head = new QVBoxLayout;
    head->setSpacing(6);
    auto *texts = new QVBoxLayout;
    texts->setSpacing(1);
    auto *title = new QLabel(QStringLiteral("实时数据监控"), page);
    title->setObjectName(QStringLiteral("title"));
    auto *sub = new QLabel(QStringLiteral("STM32F407 · 以太网直连 · RK3568 边缘网关 · MQTT"), page);
    sub->setObjectName(QStringLiteral("sub"));
    texts->addWidget(title);
    texts->addWidget(sub);
    head->addLayout(texts);

    // 工具行单独一行，避免把窗口最小宽度撑到屏幕之外
    auto *toolRow = new QHBoxLayout;
    toolRow->setSpacing(6);
    auto *winLabel = new QLabel(QStringLiteral("时间窗"), page);
    winLabel->setObjectName(QStringLiteral("h2"));
    toolRow->addWidget(winLabel);
    const int wins[] = {5, 30, 120};
    const char *winNames[] = {"5 分钟", "30 分钟", "2 小时"};
    for (int i = 0; i < 3; ++i) {
        auto *btn = new QPushButton(QString::fromUtf8(winNames[i]), page);
        const int minutes = wins[i];
        btn->setProperty("active", minutes == m_windowMin);
        connect(btn, &QPushButton::clicked, this, [this, minutes]() { setWindowMinutes(minutes); });
        toolRow->addWidget(btn);
        m_winButtons.append(btn);
    }

    toolRow->addSpacing(12);
    auto *precLabel = new QLabel(QStringLiteral("Y 轴分格"), page);
    precLabel->setObjectName(QStringLiteral("h2"));
    toolRow->addWidget(precLabel);
    // 每张卡按自己的量程分格：数值步长各不相同，用"疏密"而不是绝对值才合理
    const int divs[] = {4, 8, 6, 2};
    const char *divNames[] = {"自动", "细", "中", "粗"};
    for (int i = 0; i < 4; ++i) {
        auto *btn = new QPushButton(QString::fromUtf8(divNames[i]), page);
        const int d = divs[i];
        btn->setProperty("active", d == m_divisions);
        connect(btn, &QPushButton::clicked, this, [this, d]() { setDivisions(d); });
        btn->setFixedWidth(54);
        toolRow->addWidget(btn);
        m_precButtons.append(btn);
    }
    toolRow->addStretch(1);
    head->addLayout(toolRow);
    lay->addLayout(head);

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
        {"外部探头", "°C", 1, "#34d399", &Sample::temp_ext},
    };

    int row = 0, col = 0;
    for (const Def &d : defs) {
        auto *card = new ChartCard(QString::fromUtf8(d.title), QString::fromUtf8(d.unit), d.dec,
                                   QColor(QLatin1String(d.color)),
                                   [d](const Sample &s) { return s.*(d.field); }, page);
        card->applyTheme(m_dark);
        grid->addWidget(card, row, col);
        m_cards.append(card);
        if (++col == 3) { col = 0; ++row; }
    }
    lay->addLayout(grid, 1);

    return page;
}

void MainWindow::setWindowMinutes(int minutes)
{
    m_windowMin = minutes;
    for (int i = 0; i < m_winButtons.size(); ++i) {
        const int v = (i == 0) ? 5 : (i == 1 ? 30 : 120);
        m_winButtons[i]->setProperty("active", v == minutes);
        m_winButtons[i]->style()->unpolish(m_winButtons[i]);
        m_winButtons[i]->style()->polish(m_winButtons[i]);
    }
    for (ChartCard *c : m_cards)
        c->setWindowMinutes(minutes);
    m_api->requestHistory(minutes);
}

void MainWindow::setDivisions(int n)
{
    m_divisions = n;
    const int divs[] = {4, 8, 6, 2};
    for (int i = 0; i < m_precButtons.size() && i < 4; ++i) {
        m_precButtons[i]->setProperty("active", divs[i] == n);
        m_precButtons[i]->style()->unpolish(m_precButtons[i]);
        m_precButtons[i]->style()->polish(m_precButtons[i]);
    }
    for (ChartCard *c : m_cards)
        c->setDivisions(n);
}

// ---------------------------------------------------------------- 主题切换
void MainWindow::toggleTheme()
{
    m_dark = !m_dark;
    applyTheme();
}

void MainWindow::applyTheme()
{
    setStyleSheet(styleSheetFor(m_dark));
    if (m_themeBtn)
        m_themeBtn->setText(m_dark ? QStringLiteral("切换到浅色") : QStringLiteral("切换到深色"));

    for (ChartCard *c : m_cards)
        c->applyTheme(m_dark);

    // 小节圆点用动态属性 up 控制颜色，重新 polish 让属性选择器生效
    for (const SegRow &s : m_segs) {
        if (s.dot) {
            s.dot->style()->unpolish(s.dot);
            s.dot->style()->polish(s.dot);
        }
    }
    // 横轴刻度文字跟着换色后需要重绘
    update();
}

QWidget *MainWindow::buildDevicePage()
{
    auto *page = new QWidget(this);
    auto *layout = new QVBoxLayout(page);
    layout->setContentsMargins(18,16,18,16);
    auto *title = new QLabel(QStringLiteral("STM32F407 · 设备健康状态"), page);
    title->setObjectName("title");
    layout->addWidget(title);
    const char *names[] = {"诊断帧", "固件 / 运行时间", "上次复位", "FreeRTOS 堆", "LVGL 堆",
                           "任务栈最小余量（字）", "W25Q128 缓存", "MQTT 成功重连", "SNTP 授时",
                           "AHT20 温湿度", "BMP280 气压", "BH1750 光照"};
    for (int i=0; i<12; ++i) {
        auto *box = new QFrame(page);
        box->setObjectName("seg");
        auto *line = new QHBoxLayout(box);
        line->setContentsMargins(12,5,12,5);
        auto *name = new QLabel(QString::fromUtf8(names[i]), box);
        name->setFixedWidth(165);
        line->addWidget(name);
        if (i==3 || i==4) {
            auto *bar = new QProgressBar(box);
            bar->setFixedWidth(155);
            line->addWidget(bar);
            (i==3 ? m_heap : m_lv) = bar;
        }
        auto *value = new QLabel("--", box);
        value->setTextFormat(Qt::PlainText);
        line->addWidget(value, 1);
        m_deviceRows.append(value);
        layout->addWidget(box);
    }
    m_deviceTimeout = new QTimer(page);
    m_deviceTimeout->setSingleShot(true);
    connect(m_deviceTimeout, &QTimer::timeout, this, [this](){
        updateDevice({});
        m_deviceRows[0]->setText(QStringLiteral("网关状态读取超时"));
    });
    m_deviceTimeout->start(8000);
    return page;
}

void MainWindow::updateDevice(const QJsonObject &device)
{
    const auto d = device.value("data").toObject();
    const auto age = device.value("age_s").toDouble();
    const bool fresh = device.value("fresh").toBool() && !d.isEmpty();
    m_deviceRows[0]->setText(d.isEmpty() ? QStringLiteral("等待首帧") :
        QStringLiteral("%1 · %2 秒前").arg(fresh ? QStringLiteral("● 在线") : QStringLiteral("诊断已过期")).arg(age));
    if (!fresh) {
        for (int i=1; i<m_deviceRows.size(); ++i) m_deviceRows[i]->setText("--");
        m_heap->reset();
        m_lv->reset();
        return;
    }
    const auto up = qint64(d.value("uptime_s").toDouble());
    m_deviceRows[1]->setText(QStringLiteral("%1  ·  %2 天 %3 时 %4 分 %5 秒")
        .arg(d.value("fw").toString()).arg(up/86400).arg(up/3600%24).arg(up/60%60).arg(up%60));
    m_deviceRows[2]->setText(d.value("reset").toString());
    auto memory = [&](int row, QProgressBar *bar, int total, int avail) {
        if (!total) { bar->reset(); m_deviceRows[row]->setText("--"); return; }
        bar->setValue(qRound(100.0*(total-avail)/total));
        QString text = QStringLiteral("剩余 %1 / %2 B").arg(avail).arg(total);
        if (row==3) text += QStringLiteral(" · 最低 %1 B").arg(d.value("heap_min").toInt());
        m_deviceRows[row]->setText(text);
    };
    memory(3,m_heap,d.value("heap_total").toInt(),d.value("heap_free").toInt());
    memory(4,m_lv,d.value("lv_total").toInt(),d.value("lv_free").toInt());
    const auto stack = d.value("stack_words").toObject();
    QStringList words;
    for (const auto &key : stack.keys()) words << key + " " + QString::number(stack.value(key).toInt());
    m_deviceRows[5]->setText(words.join("   "));
    m_deviceRows[6]->setText(QStringLiteral("%1 / %2 条 · 丢弃 %3 条").arg(d.value("cache").toInt())
        .arg(d.value("capacity").toInt()).arg(d.value("dropped").toDouble()));
    m_deviceRows[7]->setText(QString::number(d.value("reconnects").toDouble()));
    int sync = d.value("sync_ok").toInt(), last = d.value("sync_age_s").toInt();
    QString syncText = sync < 0 ? QStringLiteral("未尝试") : sync ? QStringLiteral("成功") : QStringLiteral("失败");
    if (last >= 0) syncText += QStringLiteral(" · 上次成功在 %1 秒前").arg(last+int(age));
    m_deviceRows[8]->setText(syncText);
    const char *keys[] = {"aht20","bmp280","bh1750"};
    for (int i=0; i<3; ++i) {
        int v = d.value(keys[i]).toInt(-1);
        m_deviceRows[i+9]->setText(v<0 ? QStringLiteral("未知") : v ? QStringLiteral("● 正常") : QStringLiteral("● 采样失败"));
        m_deviceRows[i+9]->setStyleSheet(v<0 ? "" : v ? "color:#16a085" : "color:#e45454");
    }
}

// ---------------------------------------------------------------- 状态页
QWidget *MainWindow::buildStatusPage()
{
    auto *page = new QWidget(this);
    auto *lay = new QVBoxLayout(page);
    lay->setContentsMargins(16, 14, 16, 12);
    lay->setSpacing(10);

    auto *title = new QLabel(QStringLiteral("链路与设备诊断"), page);
    title->setObjectName(QStringLiteral("title"));
    lay->addWidget(title);
    auto *sub = new QLabel(QStringLiteral("逐段判断并显示设备实际周期、离线阈值、MQTT、补传和命令确认状态"), page);
    sub->setObjectName(QStringLiteral("sub"));
    lay->addWidget(sub);

    const char *names[] = {"STM32 采集", "STM32 网口 / 以太网", "K1 MINI 网关", "MQTT Broker",
                           "云端补传", "浏览器 / Qt 显示端"};
    for (const char *n : names) {
        auto *frame = new QFrame(page);
        frame->setObjectName(QStringLiteral("seg"));
        auto *row = new QHBoxLayout(frame);
        row->setContentsMargins(12, 9, 12, 9);
        SegRow sr;
        sr.dot = makeDot(frame);
        auto *name = new QLabel(QString::fromUtf8(n), frame);
        name->setObjectName(QStringLiteral("segName"));
        name->setFixedWidth(150);
        sr.detail = new QLabel(QStringLiteral("--"), frame);
        sr.detail->setObjectName(QStringLiteral("sub"));
        row->addWidget(sr.dot);
        row->addWidget(name);
        row->addWidget(sr.detail, 1);
        lay->addWidget(frame);
        m_segs.append(sr);
    }

    auto *panel = new QFrame(page);
    panel->setObjectName(QStringLiteral("panel"));
    auto *pl = new QVBoxLayout(panel);
    pl->setContentsMargins(14, 12, 14, 12);
    m_summary = new QLabel(QStringLiteral("--"), panel);
    m_summary->setObjectName(QStringLiteral("muted"));
    m_summary->setWordWrap(true);
    pl->addWidget(m_summary);
    lay->addWidget(panel);
    lay->addStretch(1);

    return page;
}

// ---------------------------------------------------------------- 控制页
QWidget *MainWindow::buildControlPage()
{
    auto *page = new QWidget(this);
    auto *lay = new QVBoxLayout(page);
    lay->setContentsMargins(16, 14, 16, 12);
    lay->setSpacing(12);

    auto *title = new QLabel(QStringLiteral("远程控制"), page);
    title->setObjectName(QStringLiteral("title"));
    lay->addWidget(title);
    auto *sub = new QLabel(QStringLiteral("命令经 MQTT 下行到 STM32（主题与固件 app_cloud.c 一致）"), page);
    sub->setObjectName(QStringLiteral("sub"));
    lay->addWidget(sub);

    auto *panel = new QFrame(page);
    panel->setObjectName(QStringLiteral("panel"));
    auto *pl = new QVBoxLayout(panel);
    pl->setContentsMargins(16, 14, 16, 14);
    pl->setSpacing(10);

    auto addRow = [&](const QString &name, const QVector<QPair<QString, int>> &cmds) {
        auto *row = new QHBoxLayout;
        auto *label = new QLabel(name, panel);
        label->setObjectName(QStringLiteral("dim"));
        label->setFixedWidth(110);
        row->addWidget(label);
        for (const auto &c : cmds) {
            auto *btn = new QPushButton(c.first, panel);
            const QString cmd = (name == QStringLiteral("上报周期")) ? QStringLiteral("interval")
                                                                   : (name == QStringLiteral("蜂鸣器")
                                                                          ? QStringLiteral("beep")
                                                                          : QStringLiteral("led"));
            const int val = c.second;
            connect(btn, &QPushButton::clicked, this,
                    [this, cmd, val]() { m_api->sendControl(cmd, val); });
            row->addWidget(btn);
        }
        row->addStretch(1);
        pl->addLayout(row);
    };

    addRow(QStringLiteral("LED"), {{QStringLiteral("开"), 1}, {QStringLiteral("关"), 0}});
    addRow(QStringLiteral("蜂鸣器"), {{QStringLiteral("响一声"), 1}});
    addRow(QStringLiteral("上报周期"), {{QStringLiteral("1s"), 1},
                                        {QStringLiteral("5s"), 5},
                                        {QStringLiteral("10s"), 10},
                                        {QStringLiteral("30s"), 30},
                                        {QStringLiteral("60s"), 60}});

    pl->addSpacing(6);
    m_ctrlState = new QLabel(QStringLiteral("当前状态：--"), panel);
    m_ctrlState->setObjectName(QStringLiteral("muted"));
    pl->addWidget(m_ctrlState);

    lay->addWidget(panel);
    lay->addStretch(1);
    return page;
}

// ---------------------------------------------------------------- 事件页
QWidget *MainWindow::buildEventPage()
{
    auto *page = new QWidget(this);
    auto *lay = new QVBoxLayout(page);
    lay->setContentsMargins(16, 14, 16, 12);
    lay->setSpacing(10);

    auto *title = new QLabel(QStringLiteral("告警与事件"), page);
    title->setObjectName(QStringLiteral("title"));
    lay->addWidget(title);

    m_banner = new QLabel(QStringLiteral("✓ 当前无告警，链路运行正常"), page);
    m_banner->setObjectName(QStringLiteral("banner"));
    lay->addWidget(m_banner);

    // 规则编辑区
    auto *rulePanel = new QFrame(page);
    rulePanel->setObjectName(QStringLiteral("panel"));
    m_ruleBox = new QVBoxLayout(rulePanel);
    m_ruleBox->setContentsMargins(14, 12, 14, 12);
    m_ruleBox->setSpacing(8);

    auto *holdRow = new QHBoxLayout;
    auto *holdLabel = new QLabel(QStringLiteral("条件持续"), rulePanel);
    holdLabel->setObjectName(QStringLiteral("dim"));
    m_hold = new QSpinBox(rulePanel);
    m_hold->setRange(0, 600);
    m_hold->setValue(5);
    auto *holdUnit = new QLabel(QStringLiteral("秒才触发（防抖）"), rulePanel);
    holdUnit->setObjectName(QStringLiteral("muted"));
    auto *save = new QPushButton(QStringLiteral("保存规则"), rulePanel);
    connect(save, &QPushButton::clicked, this, &MainWindow::saveRules);
    holdRow->addWidget(holdLabel);
    holdRow->addWidget(m_hold);
    holdRow->addWidget(holdUnit);
    holdRow->addStretch(1);
    holdRow->addWidget(save);
    m_ruleBox->addLayout(holdRow);

    lay->addWidget(rulePanel);

    m_evTotal = new QLabel(QStringLiteral("历史事件"), page);
    m_evTotal->setObjectName(QStringLiteral("h2"));
    lay->addWidget(m_evTotal);

    m_evTable = new QTableWidget(0, 5, page);
    m_evTable->setHorizontalHeaderLabels({QStringLiteral("时间"), QStringLiteral("规则"),
                                          QStringLiteral("状态"), QStringLiteral("数值"),
                                          QStringLiteral("说明")});
    m_evTable->verticalHeader()->setVisible(false);
    m_evTable->setEditTriggers(QAbstractItemView::NoEditTriggers);
    m_evTable->horizontalHeader()->setStretchLastSection(true);
    m_evTable->setColumnWidth(0, 150);
    m_evTable->setColumnWidth(1, 90);
    m_evTable->setColumnWidth(2, 60);
    m_evTable->setColumnWidth(3, 70);
    lay->addWidget(m_evTable, 1);

    return page;
}

// ---------------------------------------------------------------- 系统页
QWidget *MainWindow::buildSystemPage()
{
    auto *page = new QWidget(this);
    auto *lay = new QVBoxLayout(page);
    lay->setContentsMargins(16, 14, 16, 12);
    lay->setSpacing(10);

    auto *title = new QLabel(QStringLiteral("系统状态"), page);
    title->setObjectName(QStringLiteral("title"));
    auto *sub = new QLabel(QStringLiteral("RK3568 · 本机 CPU / 内存 / 磁盘 / 温度（读 /proc 与 thermal）"), page);
    sub->setObjectName(QStringLiteral("sub"));
    lay->addWidget(title);
    lay->addWidget(sub);

    auto *grid = new QGridLayout;
    grid->setSpacing(10);

    const char *names[] = {"CPU 使用率", "内存占用", "磁盘占用", "SoC 温度", "运行时长", "系统负载"};
    int row = 0, col = 0;
    for (const char *n : names) {
        auto *box = new QFrame(page);
        box->setObjectName(QStringLiteral("panel"));
        auto *bl = new QVBoxLayout(box);
        bl->setContentsMargins(14, 12, 14, 12);
        bl->setSpacing(2);

        auto *name = new QLabel(QString::fromUtf8(n), box);
        name->setObjectName(QStringLiteral("muted"));
        auto *val = new QLabel(QStringLiteral("--"), box);
        val->setObjectName(QStringLiteral("value"));
        auto *hint = new QLabel(QString(), box);
        hint->setObjectName(QStringLiteral("sub"));

        bl->addWidget(name);
        bl->addWidget(val);
        bl->addWidget(hint);
        bl->addStretch(1);

        grid->addWidget(box, row, col);
        m_sysValues.append(val);
        m_sysHints.append(hint);
        if (++col == 3) { col = 0; ++row; }
    }
    lay->addLayout(grid);
    lay->addStretch(1);

    return page;
}

void MainWindow::updateSystemInfo()
{
    // ---- CPU：/proc/stat 两次采样求差 ----
    static quint64 prevTotal = 0, prevIdle = 0;
    double cpuPercent = -1.0;
    QFile stat(QStringLiteral("/proc/stat"));
    if (stat.open(QIODevice::ReadOnly)) {
        const QList<QByteArray> f = stat.readLine().simplified().split(' ');
        stat.close();
        if (f.size() >= 5) {
            quint64 total = 0;
            for (int i = 1; i < f.size(); ++i)
                total += f.at(i).toULongLong();
            quint64 idle = f.at(4).toULongLong();
            if (f.size() > 5)
                idle += f.at(5).toULongLong();      // iowait 也算空闲
            if (prevTotal > 0 && total > prevTotal) {
                const double dt = double(total - prevTotal);
                cpuPercent = 100.0 * (dt - double(idle - prevIdle)) / dt;
            }
            prevTotal = total;
            prevIdle = idle;
        }
    }

    // ---- 内存：MemTotal / MemAvailable ----
    double memUsedPct = -1.0;
    double memUsedGb = 0, memTotalGb = 0;
    QFile mem(QStringLiteral("/proc/meminfo"));
    if (mem.open(QIODevice::ReadOnly)) {
        const QByteArray all = mem.readAll();
        mem.close();
        auto kb = [&all](const char *key) -> double {
            const int i = all.indexOf(key);
            if (i < 0)
                return 0;
            const QByteArray tail = all.mid(i + int(qstrlen(key))).trimmed();
            return tail.split(' ').value(0).toDouble() / 1024.0 / 1024.0;  // kB -> GB
        };
        memTotalGb = kb("MemTotal:");
        const double availGb = kb("MemAvailable:");
        if (memTotalGb > 0) {
            memUsedGb = memTotalGb - availGb;
            memUsedPct = 100.0 * memUsedGb / memTotalGb;
        }
    }

    // ---- 磁盘：根分区 ----
    double diskUsedPct = -1.0;
    double diskUsedGb = 0, diskTotalGb = 0;
    const QStorageInfo root = QStorageInfo::root();
    if (root.isValid() && root.bytesTotal() > 0) {
        diskTotalGb = double(root.bytesTotal()) / 1024.0 / 1024.0 / 1024.0;
        diskUsedGb = diskTotalGb - double(root.bytesAvailable()) / 1024.0 / 1024.0 / 1024.0;
        diskUsedPct = 100.0 * diskUsedGb / diskTotalGb;
    }

    // ---- SoC 温度 ----
    double tempC = -1.0;
    QFile tz(QStringLiteral("/sys/class/thermal/thermal_zone0/temp"));
    if (tz.open(QIODevice::ReadOnly)) {
        tempC = tz.readAll().trimmed().toDouble() / 1000.0;
        tz.close();
    }

    // ---- 运行时长 ----
    double upSec = -1.0;
    QFile up(QStringLiteral("/proc/uptime"));
    if (up.open(QIODevice::ReadOnly)) {
        upSec = up.readAll().split(' ').value(0).toDouble();
        up.close();
    }

    // ---- 负载 ----
    QString load3;
    QFile la(QStringLiteral("/proc/loadavg"));
    if (la.open(QIODevice::ReadOnly)) {
        const QList<QByteArray> p = la.readAll().trimmed().split(' ');
        la.close();
        if (p.size() >= 3)
            load3 = QStringLiteral("%1 / %2 / %3").arg(QString::fromLatin1(p.at(0)),
                                                       QString::fromLatin1(p.at(1)),
                                                       QString::fromLatin1(p.at(2)));
    }

    if (m_sysValues.size() < 6)
        return;

    m_sysValues[0]->setText(cpuPercent < 0 ? QStringLiteral("--")
                                           : QStringLiteral("%1 %").arg(cpuPercent, 0, 'f', 1));
    m_sysHints[0]->setText(QStringLiteral("上电后首次采样需 1.5 秒"));

    m_sysValues[1]->setText(memUsedPct < 0 ? QStringLiteral("--")
                                           : QStringLiteral("%1 %").arg(memUsedPct, 0, 'f', 1));
    m_sysHints[1]->setText(memTotalGb > 0 ? QStringLiteral("%1 / %2 GB")
                                               .arg(memUsedGb, 0, 'f', 2)
                                               .arg(memTotalGb, 0, 'f', 2)
                                         : QString());

    m_sysValues[2]->setText(diskUsedPct < 0 ? QStringLiteral("--")
                                            : QStringLiteral("%1 %").arg(diskUsedPct, 0, 'f', 1));
    m_sysHints[2]->setText(diskTotalGb > 0 ? QStringLiteral("%1 / %2 GB")
                                                 .arg(diskUsedGb, 0, 'f', 1)
                                                 .arg(diskTotalGb, 0, 'f', 1)
                                           : QString());

    m_sysValues[3]->setText(tempC < 0 ? QStringLiteral("--")
                                      : QStringLiteral("%1 °C").arg(tempC, 0, 'f', 1));
    m_sysHints[3]->setText(QStringLiteral("thermal_zone0"));

    if (upSec < 0) {
        m_sysValues[4]->setText(QStringLiteral("--"));
    } else {
        const int h = int(upSec) / 3600;
        const int m = (int(upSec) % 3600) / 60;
        m_sysValues[4]->setText(QStringLiteral("%1 小时 %2 分").arg(h).arg(m));
    }
    m_sysHints[4]->setText(QStringLiteral("自本次上电起"));

    m_sysValues[5]->setText(load3.isEmpty() ? QStringLiteral("--") : load3);
    m_sysHints[5]->setText(QStringLiteral("1 / 5 / 15 分钟平均"));
}

void MainWindow::rebuildRuleEditor(const QJsonObject &alarm)
{
    const QJsonArray rules = alarm.value(QLatin1String("rules")).toArray();
    if (rules.isEmpty())
        return;

    // 规则数量没变就不重建，避免定时刷新把用户正在输入的值冲掉
    if (m_ruleEdits.size() == rules.size())
        return;

    for (RuleEdit &e : m_ruleEdits) {
        e.lo->deleteLater();
        e.hi->deleteLater();
        e.on->deleteLater();
    }
    m_ruleEdits.clear();

    m_hold->setValue(int(alarm.value(QLatin1String("hold_s")).toDouble()));

    auto *grid = new QGridLayout;
    grid->setHorizontalSpacing(10);
    grid->setVerticalSpacing(6);
    int row = 0;
    for (const QJsonValue &v : rules) {
        const QJsonObject r = v.toObject();
        const QString key = r.value(QLatin1String("key")).toString();
        const QString label = r.value(QLatin1String("label")).toString();
        const QString unit = r.value(QLatin1String("unit")).toString();

        auto *name = new QLabel(QStringLiteral("%1 %2").arg(label, unit), nullptr);
        name->setObjectName(QStringLiteral("ruleName"));
        auto *lo = new QLineEdit;
        lo->setPlaceholderText(QStringLiteral("不限"));
        lo->setFixedWidth(84);
        auto *hi = new QLineEdit;
        hi->setPlaceholderText(QStringLiteral("不限"));
        hi->setFixedWidth(84);
        auto *on = new QCheckBox(QStringLiteral("启用"));

        const QJsonValue loV = r.value(QLatin1String("lo"));
        const QJsonValue hiV = r.value(QLatin1String("hi"));
        if (!loV.isNull() && !loV.isUndefined())
            lo->setText(QString::number(loV.toDouble(), 'g', 8));
        if (!hiV.isNull() && !hiV.isUndefined())
            hi->setText(QString::number(hiV.toDouble(), 'g', 8));
        on->setChecked(r.value(QLatin1String("enabled")).toBool());

        auto *loLbl = new QLabel(QStringLiteral("下限"));
        loLbl->setObjectName(QStringLiteral("muted"));
        auto *hiLbl = new QLabel(QStringLiteral("上限"));
        hiLbl->setObjectName(QStringLiteral("muted"));

        grid->addWidget(name, row, 0);
        grid->addWidget(loLbl, row, 1);
        grid->addWidget(lo, row, 2);
        grid->addWidget(hiLbl, row, 3);
        grid->addWidget(hi, row, 4);
        grid->addWidget(on, row, 5);
        m_ruleEdits.append({key, lo, hi, on});
        ++row;
    }
    grid->setColumnStretch(0, 2);
    grid->setColumnStretch(6, 1);
    m_ruleBox->addLayout(grid);
}

void MainWindow::saveRules()
{
    QJsonArray rules;
    for (const RuleEdit &e : m_ruleEdits) {
        QJsonObject r;
        r.insert(QLatin1String("key"), e.key);
        bool ok = false;
        const double lo = e.lo->text().trimmed().toDouble(&ok);
        r.insert(QLatin1String("lo"), ok ? QJsonValue(lo) : QJsonValue());
        const double hi = e.hi->text().trimmed().toDouble(&ok);
        r.insert(QLatin1String("hi"), ok ? QJsonValue(hi) : QJsonValue());
        r.insert(QLatin1String("enabled"), e.on->isChecked());
        rules.append(r);
    }
    QJsonObject payload;
    payload.insert(QLatin1String("hold_s"), m_hold->value());
    payload.insert(QLatin1String("rules"), rules);
    m_api->saveRules(payload);
}

// ---------------------------------------------------------------- 数据回调
void MainWindow::onHistory(const QVector<Sample> &points)
{
    for (ChartCard *c : m_cards) {
        c->clear();
        c->appendMany(points);
    }
}

void MainWindow::onSample(const Sample &s)
{
    for (ChartCard *c : m_cards)
        c->append(s);
    if (m_hint)
        m_hint->setText(QStringLiteral("实时帧 %1\n%2")
                            .arg(s.seq)
                            .arg(QDateTime::currentDateTime().toString(QStringLiteral("hh:mm:ss"))));
}

void MainWindow::onConnected(bool online)
{
    m_wsOnline = online;
    if (m_hint)
        m_hint->setText(online ? QStringLiteral("实时在线") : QStringLiteral("连接断开"));
    m_api->requestStatus();
}

void MainWindow::onNotice(const QString &text)
{
    if (m_hint)
        m_hint->setText(text);
}

void MainWindow::onStatus(const QJsonObject &st)
{
    m_deviceTimeout->start(8000);
    updateDevice(st.value("device").toObject());
    const QJsonValue ageV = st.value(QLatin1String("last_age_s"));
    const QJsonObject link = st.value(QLatin1String("link")).toObject();
    const double age = ageV.isNull() ? 1e9 : ageV.toDouble();
    const QString source = st.value(QLatin1String("source")).toString();
    const bool fresh = st.value("online").toBool();
    const bool fromDevice = fresh && source != QLatin1String("sim");

    const QJsonObject mqtt = st.value(QLatin1String("mqtt")).toObject();
    const QJsonObject fwd = st.value(QLatin1String("forward")).toObject();
    const QJsonObject alarm = st.value(QLatin1String("alarm")).toObject();
    const QJsonArray activeAlarms = alarm.value(QLatin1String("active")).toArray();
    const QJsonObject state = st.value(QLatin1String("state")).toObject();

    if (m_segs.size() == 6) {
        setDot(m_segs[0].dot, fromDevice);
        m_segs[0].detail->setText(QStringLiteral("来源 %1 · 最近帧 %2 秒前 · 周期 %3 秒 · 阈值 %4 秒")
                                      .arg(source.isEmpty() ? QStringLiteral("--") : source)
                                      .arg(age > 1e8 ? QStringLiteral("--") : QString::number(age, 'f', 1))
                                      .arg(fmt(link.value("report_interval_s")))
                                      .arg(fmt(link.value("offline_timeout_s"))));
        setDot(m_segs[1].dot, fromDevice);
        m_segs[1].detail->setText(fromDevice
                                      ? QStringLiteral("网口直连 broker · 设备在线")
                                      : QStringLiteral("网口无设备帧"));
        setDot(m_segs[2].dot, true);
        m_segs[2].detail->setText(QStringLiteral("库中 %1 行 · 运行 %2 分钟")
                                      .arg(st.value(QLatin1String("db_rows")).toInt())
                                      .arg(int(st.value(QLatin1String("uptime_s")).toDouble() / 60)));
        setDot(m_segs[3].dot, mqtt.value(QLatin1String("connected")).toBool());
        m_segs[3].detail->setText(QStringLiteral("%1:%2 · 主题 %3")
                                      .arg(mqtt.value(QLatin1String("host")).toString())
                                      .arg(mqtt.value(QLatin1String("port")).toInt())
                                      .arg(mqtt.value(QLatin1String("topic")).toString()));
        setDot(m_segs[4].dot, fwd.value(QLatin1String("connected")).toBool());
        const int pending = fwd.value(QLatin1String("pending")).toInt();
        m_segs[4].detail->setText(pending > 0
                                      ? QStringLiteral("待补传 %1 条").arg(pending)
                                      : QStringLiteral("已同步 %1 条").arg(fwd.value(QLatin1String("sent_total")).toInt()));
        setDot(m_segs[5].dot, m_wsOnline);
        m_segs[5].detail->setText(m_wsOnline ? QStringLiteral("WebSocket 已连接")
                                            : QStringLiteral("WebSocket 断开"));
    }

    if (m_summary) {
        // 出口由网关注入（tools/net-failover.sh 维护）：有线优先，掉线自动切 WiFi
        const QJsonObject net = st.value(QLatin1String("net")).toObject();
        const QString exitDev = net.value(QLatin1String("exit_dev")).toString();
        const QString exitKind = net.value(QLatin1String("exit_kind")).toString();
        QString exitTxt = exitDev.isEmpty() ? QStringLiteral("--") : exitDev;
        if (exitKind == QLatin1String("wired"))
            exitTxt = QStringLiteral("有线 ") + exitDev;
        else if (exitKind == QLatin1String("wifi"))
            exitTxt = QStringLiteral("WiFi ") + exitDev;

        QString cmdText;
        const QJsonObject commands = st.value(QLatin1String("commands")).toObject();
        const QJsonArray recent = commands.value(QLatin1String("recent")).toArray();
        if (!recent.isEmpty()) {
            const QJsonObject cmd = recent.last().toObject();
            cmdText = QStringLiteral(" · 命令 #%1 %2：%3")
                          .arg(cmd.value(QLatin1String("cmd_id")).toInt())
                          .arg(cmd.value(QLatin1String("cmd")).toString())
                          .arg(cmd.value(QLatin1String("status")).toString());
        }
        m_summary->setText(QStringLiteral("数据点 %1 · 库中 %2 行 · 待补传 %3 · 序号 %4 · 周期 %5 秒 · "
                                          "出口 %6 · 当前告警 %7 条%8")
                               .arg(st.value(QLatin1String("count")).toInt())
                               .arg(st.value(QLatin1String("db_rows")).toInt())
                               .arg(fwd.value(QLatin1String("pending")).toInt())
                               .arg(st.value(QLatin1String("seq")).toInt())
                               .arg(state.value(QLatin1String("interval")).toInt())
                               .arg(exitTxt)
                                .arg(activeAlarms.size())
                                .arg(cmdText));
    }
    if (m_ctrlState) {
        m_ctrlState->setText(QStringLiteral("当前状态：LED %1 · 蜂鸣器 %2 · 上报周期 %3 秒")
                                 .arg(state.value(QLatin1String("led")).toInt() ? QStringLiteral("开")
                                                                                : QStringLiteral("关"))
                                 .arg(state.value(QLatin1String("beep")).toInt() ? QStringLiteral("开")
                                                                                 : QStringLiteral("关"))
                                 .arg(state.value(QLatin1String("interval")).toInt()));
    }

    if (m_banner) {
        if (activeAlarms.isEmpty()) {
            m_banner->setText(QStringLiteral("✓ 当前无告警，链路运行正常"));
            m_banner->setStyleSheet(QString());
        } else {
            QStringList msgs;
            for (const QJsonValue &v : activeAlarms)
                msgs << v.toObject().value(QLatin1String("msg")).toString();
            m_banner->setText(QStringLiteral("⚠ 告警中：") + msgs.join(QStringLiteral("　|　")));
            m_banner->setStyleSheet(QLatin1String(kBannerAlarm));
        }
    }
    refreshNavBadge(activeAlarms.size());
}

void MainWindow::onAlarm(const QJsonObject &alarm)
{
    rebuildRuleEditor(alarm);
}

void MainWindow::onEvents(const QJsonArray &events, int total)
{
    if (!m_evTable)
        return;
    m_evTable->setRowCount(events.size());
    for (int i = 0; i < events.size(); ++i) {
        const QJsonObject e = events.at(i).toObject();
        const qint64 ms = qint64(e.value(QLatin1String("ts")).toDouble() * 1000);
        const QString time = QDateTime::fromMSecsSinceEpoch(ms)
                                 .toString(QStringLiteral("yyyy-MM-dd hh:mm:ss"));
        const bool trig = e.value(QLatin1String("state")).toString() == QLatin1String("trigger");
        auto *t = new QTableWidgetItem(time);
        auto *rule = new QTableWidgetItem(e.value(QLatin1String("rule")).toString());
        auto *st = new QTableWidgetItem(trig ? QStringLiteral("告警") : QStringLiteral("恢复"));
        st->setForeground(trig ? QColor(m_dark ? "#f87171" : "#dc2626")
                               : QColor(m_dark ? "#34d399" : "#0f9d63"));
        auto *val = new QTableWidgetItem(fmt(e.value(QLatin1String("value"))));
        auto *msg = new QTableWidgetItem(e.value(QLatin1String("msg")).toString());
        m_evTable->setItem(i, 0, t);
        m_evTable->setItem(i, 1, rule);
        m_evTable->setItem(i, 2, st);
        m_evTable->setItem(i, 3, val);
        m_evTable->setItem(i, 4, msg);
    }
    if (m_evTotal)
        m_evTotal->setText(QStringLiteral("历史事件（共 %1 条）").arg(total));
}
