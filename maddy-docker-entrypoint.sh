#!/bin/sh
# 将只读挂载的 /host_maddy_data 同步到 /data（命名卷），再启动 Maddy。
if [ -d /host_maddy_data ]; then
  for f in maddy.conf passwd maddy_outbound_filter.py spam_filter.py mail_policy.json; do
    if [ -f "/host_maddy_data/$f" ]; then
      cp "/host_maddy_data/$f" "/data/$f" || echo "entrypoint: WARNING: cp $f failed" >&2
    fi
  done
  if [ -d /host_maddy_data/tls ]; then
    mkdir -p /data/tls
    cp -r /host_maddy_data/tls/. /data/tls/ 2>/dev/null || true
  fi
fi
if [ ! -f /data/maddy.conf ]; then
  echo "entrypoint: FATAL: /data/maddy.conf missing" >&2
  ls -la /host_maddy_data 2>&1 || true
  exit 1
fi
if [ "$#" -eq 0 ]; then
  set -- run
fi
exec /bin/maddy -config /data/maddy.conf "$@"
