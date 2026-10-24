#!/usr/bin/env bash
# Samples the load stack every few seconds while a test runs, one CSV row per value:
#   time,source,metric,value
# CPU and memory of every container, operations per second and cache hits/misses of both Redis
# instances, and the number of Postgres connections. Stop it with kill. Used by load/run.sh.
OUT="${1:?usage: sample.sh <out.csv>}"
EVERY="${2:-5}"
P=(docker compose -p shorty-load)
echo "time,source,metric,value" > "$OUT"
while true; do
  now="$(date +%s)"
  docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' 2>/dev/null | grep '^shorty-load-' |
    while IFS=, read -r name cpu mem; do
      svc="${name#shorty-load-}"; svc="${svc%-1}"
      echo "$now,$svc,cpu_percent,${cpu%\%}" >> "$OUT"
      used="${mem%% /*}"
      case "$used" in
        *GiB) mb="$(echo "${used%GiB} * 1024" | bc)" ;;
        *MiB) mb="${used%MiB}" ;;
        *KiB) mb="$(echo "${used%KiB} / 1024" | bc -l)" ;;
        *) mb=0 ;;
      esac
      echo "$now,$svc,memory_mb,$mb" >> "$OUT"
    done
  for svc in redis redis-cache; do
    "${P[@]}" exec -T "$svc" redis-cli info stats 2>/dev/null | tr -d '\r' |
      grep -E '^(instantaneous_ops_per_sec|keyspace_hits|keyspace_misses|evicted_keys):' |
      while IFS=: read -r key value; do echo "$now,$svc,$key,$value" >> "$OUT"; done
  done
  conns="$("${P[@]}" exec -T postgres psql -U shortener -d url_shortener -Atc \
    "select count(*) from pg_stat_activity where datname = 'url_shortener'" 2>/dev/null)"
  echo "$now,postgres,connections,$conns" >> "$OUT"
  sleep "$EVERY"
done
