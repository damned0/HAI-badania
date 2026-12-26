#!/bin/bash
# 26.12: zamiennik `gh release download TAG --pattern P ... [--repo R] [--clobber]` — paczki danych leza na serwerze HAI
# (nie w repo). Adres i haslo: sekrety HAI_DANE_URL / HAI_DANE_AUTH (przekazane w env workflowu). Bez --pattern = cala paczka.
set -euo pipefail
TAG=$1; shift; PAT=()
while [ $# -gt 0 ]; do case "$1" in --pattern|-p) PAT+=("$2"); shift 2;; --repo|-R|-D|--dir) shift 2;; *) shift;; esac; done
: "${HAI_DANE_URL:?brak sekretu HAI_DANE_URL}"; : "${HAI_DANE_AUTH:?brak sekretu HAI_DANE_AUTH}"
L=$(curl -fsS --retry 5 -u "$HAI_DANE_AUTH" "$HAI_DANE_URL/$TAG/lista.txt")
n=0
while read -r f; do
  [ -z "$f" ] && continue; ok=0
  if [ ${#PAT[@]} -eq 0 ]; then ok=1; else for p in "${PAT[@]}"; do [[ "$f" == $p ]] && ok=1 && break; done; fi
  [ $ok -eq 1 ] || continue
  curl -fsS --retry 5 --retry-all-errors -u "$HAI_DANE_AUTH" "$HAI_DANE_URL/$TAG/$f" -o "$f"; n=$((n+1))
done <<< "$L"
echo "pobierz_dane: $TAG — $n plikow"; [ $n -gt 0 ]
