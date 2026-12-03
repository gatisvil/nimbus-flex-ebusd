#!/bin/sh
# Example: ebusd in Docker, active mode, raw log for decoder/bn.py. no --readonly, polls r1/r2/r5 messages every 30 s. Never poll 2001 from 31.
docker run -d --name ebusd --restart unless-stopped --log-opt max-size=10m --log-opt max-file=3 \
  --device /dev/ttyACM0 --env-file /opt/ebusd/mqtt.env -v /etc/localtime:/etc/localtime:ro \
  -v /opt/ebusd/config:/config:ro -v /opt/ebusd/dump:/dump -v /opt/ebusd/log:/log john30/ebusd \
  --foreground --device=ens:/dev/ttyACM0 --configpath=/config --scanconfig=off --pollinterval=30 \
  --dump --dumpfile=/dump/ebus_dump.bin --dumpsize=10240 \
  --lograwdata --lograwdatafile=/log/ebus_raw.log --lograwdatasize=51200 --log=all:notice \
  --mqtthost=<MQTT_HOST> --mqttport=1883 --mqttuser=ebusd \
  --mqttint=/config/mqtt-hassio.cfg --mqttjson --mqttretain \
  '--mqttvar=filter-direction=r|u' '--mqttvar=filter-non-circuit=scan|boiler|broadcast|ignored'
