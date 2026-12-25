#include "apiclient.h"

#include <QDateTime>
#include <QJsonDocument>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QTimer>
#include <QUrl>
#include <QWebSocket>

namespace {
QJsonObject parseObject(const QByteArray &raw)
{
    return QJsonDocument::fromJson(raw).object();
}
}  // namespace

ApiClient::ApiClient(QObject *parent)
    : QObject(parent),
      m_net(new QNetworkAccessManager(this)),
      m_ws(new QWebSocket(QString(), QWebSocketProtocol::VersionLatest, this))
{
    qRegisterMetaType<Sample>("Sample");
    qRegisterMetaType<QVector<Sample>>("QVector<Sample>");

    connect(m_ws, &QWebSocket::connected, this, &ApiClient::onWsConnected);
    connect(m_ws, &QWebSocket::disconnected, this, &ApiClient::onWsDisconnected);
    connect(m_ws, &QWebSocket::textMessageReceived, this, &ApiClient::onWsText);

    m_retry = new QTimer(this);
    m_retry->setInterval(2000);
    connect(m_retry, &QTimer::timeout, this, &ApiClient::reconnect);
}

void ApiClient::start(const QString &baseUrl)
{
    m_base = baseUrl;
    QString ws = baseUrl;
    if (ws.startsWith(QLatin1String("https")))
        ws.replace(0, 5, QStringLiteral("wss"));
    else
        ws.replace(0, 4, QStringLiteral("ws"));
    m_wsUrl = ws + QStringLiteral("/ws");
    reconnect();
}

void ApiClient::reconnect()
{
    if (m_ws->state() != QAbstractSocket::UnconnectedState)
        return;
    m_ws->open(QUrl(m_wsUrl));
}

void ApiClient::onWsConnected()
{
    m_retry->stop();
    emit connectedChanged(true);
    emit notice(QStringLiteral("实时通道已连接"));
}

void ApiClient::onWsDisconnected()
{
    emit connectedChanged(false);
    emit notice(QStringLiteral("实时通道断开，2 秒后重连"));
    m_retry->start();
}

void ApiClient::onWsText(const QString &text)
{
    const QJsonObject obj = QJsonDocument::fromJson(text.toUtf8()).object();
    const QString type = obj.value(QLatin1String("type")).toString();
    QJsonObject data;
    if (type == QLatin1String("sample"))
        data = obj.value(QLatin1String("data")).toObject();
    else if (type == QLatin1String("hello"))
        data = obj.value(QLatin1String("sample")).toObject();
    else
        return;

    if (data.isEmpty())
        return;
    const Sample s = Sample::fromJson(data);
    if (s.ts <= 0)
        return;
    emit sampleReady(s);
}

QNetworkReply *ApiClient::get(const QString &path)
{
    return m_net->get(QNetworkRequest(QUrl(m_base + path)));
}

QNetworkReply *ApiClient::post(const QString &path, const QJsonObject &body)
{
    QNetworkRequest req(QUrl(m_base + path));
    req.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    return m_net->post(req, QJsonDocument(body).toJson(QJsonDocument::Compact));
}

void ApiClient::requestHistory(int minutes)
{
    QNetworkReply *reply = get(QStringLiteral("/api/history?minutes=%1").arg(minutes));
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError) {
            emit notice(QStringLiteral("历史数据拉取失败：") + reply->errorString());
            return;
        }
        const QJsonObject root = parseObject(reply->readAll());
        const QJsonArray arr = root.value(QLatin1String("points")).toArray();
        QVector<Sample> points;
        points.reserve(arr.size());
        for (const QJsonValue &v : arr) {
            const Sample s = Sample::fromJson(v.toObject());
            if (s.ts > 0)
                points.append(s);
        }
        emit historyReady(points);
        emit notice(QStringLiteral("历史 %1 点（%2）")
                        .arg(points.size())
                        .arg(root.value(QLatin1String("origin")).toString()));
    });
}

void ApiClient::requestStatus()
{
    QNetworkReply *reply = get(QStringLiteral("/api/status"));
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError)
            return;
        emit statusReady(parseObject(reply->readAll()));
    });
}

void ApiClient::requestAlarm()
{
    QNetworkReply *reply = get(QStringLiteral("/api/alarm"));
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError)
            return;
        emit alarmReady(parseObject(reply->readAll()));
    });
}

void ApiClient::requestEvents(int limit)
{
    QNetworkReply *reply = get(QStringLiteral("/api/events?limit=%1").arg(limit));
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError)
            return;
        const QJsonObject root = parseObject(reply->readAll());
        emit eventsReady(root.value(QLatin1String("events")).toArray(),
                         root.value(QLatin1String("total")).toInt());
    });
}

void ApiClient::saveRules(const QJsonObject &payload)
{
    QNetworkReply *reply = post(QStringLiteral("/api/alarm/rules"), payload);
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError) {
            emit notice(QStringLiteral("规则保存失败：") + reply->errorString());
            return;
        }
        emit notice(QStringLiteral("规则已保存并生效"));
        emit alarmReady(parseObject(reply->readAll()));
    });
}

void ApiClient::sendControl(const QString &cmd, int val)
{
    QJsonObject body;
    body.insert(QLatin1String("cmd"), cmd);
    body.insert(QLatin1String("val"), val);
    QNetworkReply *reply = post(QStringLiteral("/api/control"), body);
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError) {
            emit notice(QStringLiteral("命令发送失败：") + reply->errorString());
            return;
        }
        const QJsonObject root = parseObject(reply->readAll());
        emit notice(root.value(QLatin1String("sent")).toBool()
                        ? QStringLiteral("命令 #%1 已下发，等待设备确认").arg(root.value(QLatin1String("cmd_id")).toInt())
                        : QStringLiteral("命令未发出（链路未就绪）"));
        requestStatus();
    });
}
