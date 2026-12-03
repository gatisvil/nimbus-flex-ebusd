# bn.py – passive BridgeNet decoder

Follows the ebusd raw log (`--lograwdata`) and decodes what ebusd does not:
- rolling broadcast frames (`2010`, `200f`, `2020`, `200e`) split into `[ID][value]` pairs;
- weekly schedules (`2051`), including ebusd's own `2051` writes;
- holiday (`2071`) and Sensys clock offset (`2070`);
- heat pump status `c94b` and `4bfd` from Sensys's `2000` read.

Results are published to MQTT under `nimbus_bn/...`, with Home Assistant discovery (device "Nimbus BridgeNet dekodētājs"). **It never sends anything on the bus.**

## Files
- `catalog.json` – which IDs become HA sensors: name, scale, unit, enum, Sensys menu number. Names and descriptions are in Latvian; translate freely.
- `lens.json`, `state.json`, `schedules.json` – created at run time.

## Setup
```
pip install paho-mqtt
export BN_MQTT_HOST=<mqtt host> BN_MQTT_USER=ebusd BN_MQTT_PASS=<password>
export BN_RAWLOG=/opt/ebusd/log/ebus_raw.log
python3 bn.py
```
`nimbus-bridgenet.service` is a systemd example (add `Environment=` lines). Without `BN_MQTT_PASS`, the password is read from `EBUSD_MQTTPASS=` in `/opt/ebusd/mqtt.env`.
