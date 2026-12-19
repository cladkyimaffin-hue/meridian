---
document_id: "ZABBIX-SMTP-RELAY-WMSSQL-2026-001"
title: "SMTP-релей Postfix на wmssql-analytics для уведомлений Zabbix"
document_type: "setup"
status: "completed"
priority: "medium"
date_created: 2026-12-19
date_modified: 2026-12-19
next_review: 2027-03-19
author: "Qoder"
category: "zabbix"
tags: [Monitoring, Zabbix, Linux-Server, Networking, Alerting, Configuration, Security]
ai_summary: "Postfix-релей на wmssql-analytics (192.168.12.202), который принимает почту от Zabbix на порту 25 без аутентификации и передаёт её прямой доставкой в mx.yandex.ru:25 от имени meridian-nn.com. Описаны настройки Postfix, ограничение релея одним адресом источника, правило ufw, специальный маршрут через шлюз 192.168.12.1 ради чистого исходящего IP 95.79.111.116, проверка доставки и откат. Паролей в цепочке нет."
dont_repeat: ["Список серверов и IP — в Monitoring/AI-environment_facts-meridian-monitoring.md", "Схема почтовых уведомлений Zabbix и формат тем — в zabbix/Настройка-MSSQL-мониторинга-WMSDB.md, раздел 8"]
related_files: ["zabbix/Настройка-MSSQL-мониторинга-WMSDB.md", "zabbix/config-export/Notifications-backup.yaml"]
schema_version: "1.1"
environment: "production"
hostname: "wmssql-analytics"
keywords: [Postfix, SMTP-релей, wmssql-analytics, 192.168.12.202, mx.yandex.ru, netplan, политмаршрутизация, ufw, 95.79.111.116, meridian-nn.com]
last_verified: 2026-12-19
---

# SMTP-релей Postfix на `wmssql-analytics`

Единственная задача релея — принимать почту от Zabbix и передавать её в `mx.yandex.ru`.
Благодаря ему в цепочке уведомлений **нет ни одного пароля**: Zabbix не ходит в
`smtp.yandex.ru` и не хранит пароль приложения, а отдаёт письмо локальному агенту,
который доставляет его прямым SMTP без аутентификации.

Схема цепочки и формат тем писем — в
`zabbix/Настройка-MSSQL-мониторинга-WMSDB.md`, раздел 8. Здесь только сам релей.

---

## 1. Где стоит и почему именно там

| | |
|---|---|
| Хост | `wmssql-analytics`, 192.168.12.202 |
| Что это | ВМ `wmsSQL-Analytics` на гипервизоре `HostWMS`, Ubuntu 24.04.4 (клон `wmsWiFi`) |
| Занятость | Grafana (3000), Superset (8090), Prometheus, Caddy (80), `wms-constructor`, 7 docker-контейнеров |
| Порт 25 до установки | свободен, конфликтов не было |

Почтовый агент сознательно не поставили на `wmswifi`, где крутится сам Zabbix: там он
не нужен ни для чего, кроме уведомлений. `wmssql-analytics` подошла как свободная по
этому профилю машина.

---

## 2. Установка и конфигурация

Установка (`[W]`, 2026-12-19):

```bash
sudo apt-get install -y postfix bsd-mailx
```

Ключевые параметры заданы через `postconf -e` (семантика установщика «Интернет-сайт»):

| Параметр | Значение | Зачем |
|---|---|---|
| `myhostname` | `mail-out.meridian-nn.com` | имя в HELO/EHLO при доставке наружу |
| `mydomain`, `myorigin` | `meridian-nn.com` | домен для локально создаваемой почты |
| `inet_interfaces` | `192.168.12.202, 127.0.0.1` | слушать только LAN-адрес и loopback, не docker-сети |
| `inet_protocols` | `ipv4` | на машине отключён IPv6 (`/etc/sysctl.d/99-disable-ipv6.conf`) |
| `mynetworks` | `127.0.0.0/8 192.168.12.154/32` | релеить **только** для Zabbix |
| `mydestination` | `$myhostname, localhost.$mydomain, localhost` | **без** `meridian-nn.com`, иначе почта на `bazrov@` считалась бы локальной и вернулась бы ошибкой «User unknown» |
| `relayhost` | пусто | доставка прямая, в MX получателя |
| `smtp_tls_security_level` | `may` | шифровать наружу, если принимающая сторона поддерживает |
| `smtpd_tls_security_level` | `none` | на вход TLS не нужен — трафик внутри LAN |
| `smtpd_relay_restrictions` | `permit_mynetworks, reject_unauth_destination` | нет открытого релея |

Проверка фактического состояния: `sudo postconf -n`.

**Почему `mydestination` без `meridian-nn.com` — важно.** Если домен попадает в
`mydestination`, Postfix считает почту на `bazrov@meridian-nn.com` *локальной* и ищет
на машине учётную запись `bazrov`. Её нет — письмо вернулось бы с ошибкой
«User unknown in local recipient table» вместо доставки в Яндекс.

---

## 3. Маршрут наружу: почему через `192.168.12.1`

У `wmssql-analytics` шлюз по умолчанию `192.168.12.176`, и через него машина выходит
в интернет с IP `82.208.114.11` (`82-208-114-11.dynamic.mts-nn.ru`, MTS). Этот адрес
**занесён в три блок-листа** (проверено 2026-12-19):

| Список | Код ответа | Что значит |
|---|---|---|
| Spamhaus XBL | `127.0.0.4` | адрес в составе CBL — источник нежелательного трафика |
| Spamhaus PBL | `127.0.0.11` | диапазон провайдера, с которого нельзя слать почту напрямую |
| Barracuda | `127.0.0.2` | занесён |

Второй шлюз в той же подсети — `192.168.12.1` (ErTelecom). Через него машина выходит с
`95.79.111.116` (`95x79x111x116.static-business.nn.ertelecom.ru`) — статический
бизнес-адрес, из блок-листов попадает только в PBL (тот же ISP-диапазон).

Поэтому почтовые диапазоны Яндекса направлены через `192.168.12.1`, а всё остальное —
как было:

```yaml
# /etc/netplan/50-cloud-init.yaml
network:
  version: 2
  ethernets:
    eth0:
      dhcp4: no
      addresses: [192.168.12.202/24]
      nameservers:
          addresses: [192.168.0.65]
      routes:
        - to: default
          via: 192.168.12.176      # обычный трафик — не тронут
        - to: 77.88.21.0/24
          via: 192.168.12.1        # почта Яндекса (mx.yandex.ru)
        - to: 77.88.22.0/24
          via: 192.168.12.1        # почта Яндекса, второй диапазон
```

После правки: `sudo netplan generate && sudo netplan apply`.

**Почему дефолтный шлюз не меняли.** Через `192.168.12.176` ходят Prometheus,
Superset, загрузки Docker и связка Telegram-бота (`/home/user/auto_tunnel.sh`).
Смена исходящего IP для всего хоста задела бы их все, поэтому маршрут сужен ровно до
почтовых диапазонов.

**Слабое место схемы.** Маршруты указаны на сети `77.88.21.0/24` и `77.88.22.0/24`.
Если у `mx.yandex.ru` однажды окажется адрес вне них, письмо уйдёт через старый шлюз и
может попасть в «Спам». Проверка одной командой:

```bash
ip route get 77.88.21.249     # должно быть: via 192.168.12.1
```

---

## 4. Правило брандмауэра

```bash
sudo ufw allow from 192.168.12.154 to 192.168.12.202 port 25 proto tcp \
     comment "Zabbix mail relay (wmswifi)"
```

Только один источник. Порт 25 не выставлен наружу и не открыт для всей подсети.

---

## 5. Что проверено (2026-12-19)

| Проверка | Результат |
|---|---|
| Реле слушает | `192.168.12.202:25` и `127.0.0.1:25` |
| Кто может релеить | только `127.0.0.0/8` и `192.168.12.154`; чужой источник получает отказ |
| Исходящий IP через `192.168.12.1` | `95.79.111.116` (замерен запросом к внешнему сервису через этот маршрут) |
| Исходящий IP по умолчанию | `82.208.114.11` (не изменён) |
| Доставка в `mx.yandex.ru` | `status=sent (250 2.0.0 Ok: queued on mail-nwsmtp-mxfront-production-main-…)` — дважды, задержка 0,5–1,3 с |
| Куда легли письма | оба во «Входящие» `bazrov@meridian-nn.com` (подтверждено администратором) |
| Очередь после тестов | пуста |

---

## 6. Эксплуатация

```bash
mailq                                  # очередь
sudo tail -f /var/log/mail.log         # лог, ключевые слова: status=sent / status=deferred / status=bounced
sudo postqueue -f                      # немедленно повторить всё в очереди
systemctl status postfix
```

Типичные статусы в `mail.log`:

- `status=sent` — доставлено, принимающая сторона приняла;
- `status=deferred` — временная ошибка, Postfix повторит сам;
- `status=bounced` — постоянная ошибка, письмо возвращено отправителю.

Диагностика маршрута наружу: `ip route get 77.88.21.249` (см. раздел 3).

---

## 7. Откат

| Шаг | Команда |
|---|---|
| Остановить релей | `sudo systemctl disable --now postfix` |
| Убрать правило firewall | `sudo ufw delete allow from 192.168.12.154 to 192.168.12.202 port 25 proto tcp` |
| Убрать маршруты | удалить два блока `routes` из `/etc/netplan/50-cloud-init.yaml`, затем `sudo netplan apply` |
| Удалить пакет | `sudo apt-get purge postfix bsd-mailx` |
| Вернуть Zabbix на прямую отправку | тип медиа 72: `smtp_server = smtp.yandex.ru`, `smtp_port = 465`, `smtp_security = 2`, `smtp_authentication = 1`, `status = 1` до ввода пароля |

Резервная копия netplan лежит на сервере:
`/etc/netplan/50-cloud-init.yaml.bak-20261219`.

---

## 8. Что сознательно не делали

- **Не меняли дефолтный шлюз** хоста — см. раздел 3.
- **Не использовали существующий контейнер `one-smtp-relay-1`** на `wmswifi`
  (Postfix 3.8.0 в docker-сети `one_default`): у него `myhostname =
  69f491e04c91.localdomain`, пустой `relayhost`, порт 25 не проброшен на хост, а в
  логах за 4 месяца только перезапуски — почта через него фактически не ходила. Он
  привязан к стеку Wimark ONE, связывать с ним уведомления не стали.
- **Не настраивали DKIM/DMARC** — домен `meridian-nn.com` не имеет ни DKIM-записи,
  ни DMARC, SPF разрешает отправку только серверам Яндекса. Правка SPF осталась за
  администратором (панель Yandex 360), см. раздел 8.8 в
  `zabbix/Настройка-MSSQL-мониторинга-WMSDB.md`.
- **Не ставили `mailutils`/`s-nail`** — для релея достаточно `bsd-mailx` для ручных
  проверок.
