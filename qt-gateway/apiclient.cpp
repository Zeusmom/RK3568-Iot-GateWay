#include "apiclient.h"

#include <QDateTime>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QTimer>
#include <QUrl>
#include <QWebSocket>

ApiClient::ApiClient(QObject *parent)
    : QObject(parent), m_net(new QNetworkAccessManager(this)), m_ws(new QWebSocket(QString(), QWebSocketProtocol::VersionLatest, this))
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

void ApiClient::requestHistory(int minutes)
{
    QUrl url(m_base + QStringLiteral("/api/history?minutes=%1").arg(minutes));
    QNetworkReply *reply = m_net->get(QNetworkRequest(url));
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        reply->deleteLater();
        if (reply->error() != QNetworkReply::NoError) {
            emit notice(QStringLiteral("历史数据拉取失败：") + reply->errorString());
            return;
        }
        const QJsonObject root = QJsonDocument::fromJson(reply->readAll()).object();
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

void ApiClient::sendControl(const QString &cmd, int val)
{
    QNetworkRequest req(QUrl(m_base + QStringLiteral("/api/control")));
    req.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    QJsonObject body;
    body.insert(QLatin1String("cmd"), cmd);
    body.insert(QLatin1String("val"), val);
    QNetworkReply *reply = m_net->post(req, QJsonDocument(body).toJson(QJsonDocument::Compact));
    connect(reply, &QNetworkReply::finished, reply, &QNetworkReply::deleteLater);
}
