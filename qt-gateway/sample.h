#pragma once

#include <QJsonObject>
#include <QLatin1String>
#include <cmath>

/**
 * 一帧采样。与 STM32 固件 app_pack.c / 网关 /api 返回的字段一一对应。
 * 缺省用 NaN 表示"该通道无效"（固件用字符串 "null" 表达同一语义），不要伪造 0。
 */
struct Sample {
    double ts = 0;
    int seq = 0;
    double temp = NAN;
    double humi = NAN;
    double lux = NAN;
    double press = NAN;
    double uv = NAN;
    double temp_ext = NAN;
    double humi_ext = NAN;

    static double num(const QJsonObject &o, const char *key)
    {
        const QJsonValue v = o.value(QLatin1String(key));
        return v.isDouble() ? v.toDouble() : NAN;
    }

    static Sample fromJson(const QJsonObject &o)
    {
        Sample s;
        s.ts = num(o, "ts");
        s.seq = o.value(QLatin1String("seq")).toInt();
        s.temp = num(o, "temp");
        s.humi = num(o, "humi");
        s.lux = num(o, "lux");
        s.press = num(o, "press");
        s.uv = num(o, "uv");
        s.temp_ext = num(o, "temp_ext");
        s.humi_ext = num(o, "humi_ext");
        return s;
    }
};
