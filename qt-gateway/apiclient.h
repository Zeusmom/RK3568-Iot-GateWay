#pragma once

#include <QJsonArray>
#include <QJsonObject>
#include <QObject>
#include <QVector>

#include "sample.h"

class QNetworkAccessManager;
class QNetworkReply;
class QWebSocket;
class QTimer;

/**
 * 与现有 Python 网关通信：HTTP 拉历史/状态/事件、WebSocket 收实时帧、HTTP 下发命令。
 * Qt 只做本地显示端，业务逻辑仍然在网关里，避免两套逻辑漂移。
 */
class ApiClient : public QObject {
    Q_OBJECT
public:
    explicit ApiClient(QObject *parent = nullptr);

    void start(const QString &baseUrl);       // 形如 http://192.168.1.205:8000
    void requestHistory(int minutes);
    void requestStatus();
    void requestAlarm();
    void requestEvents(int limit = 100);
    void saveRules(const QJsonObject &payload);
    void sendControl(const QString &cmd, int val);

signals:
    void historyReady(const QVector<Sample> &points);
    void sampleReady(const Sample &s);
    void connectedChanged(bool online);
    void notice(const QString &text);
    void statusReady(const QJsonObject &status);
    void alarmReady(const QJsonObject &alarm);
    void eventsReady(const QJsonArray &events, int total);

private slots:
    void onWsConnected();
    void onWsDisconnected();
    void onWsText(const QString &text);
    void reconnect();

private:
    QNetworkReply *get(const QString &path);
    QNetworkReply *post(const QString &path, const QJsonObject &body);

    QString m_base;
    QString m_wsUrl;
    QNetworkAccessManager *m_net = nullptr;
    QWebSocket *m_ws = nullptr;
    QTimer *m_retry = nullptr;
};

Q_DECLARE_METATYPE(Sample)
