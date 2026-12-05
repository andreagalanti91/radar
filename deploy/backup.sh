#!/usr/bin/env bash
# Backup completo del repository (Mac e Linux). Guida: BACKUP.md. Richiesta dell'utente del 05/12/2026.
# Uso:   bash backup.sh "<cartella di uscita>"        es. la cartella «Radar backup» di Google Drive sul computer
# Crea:  radar-AAAA-MM-GG.bundle         tutti i rami e tutta la cronologia (ripristino: git clone <file>.bundle radar)
#        radar-AAAA-MM-GG.manifest.txt   data, impronta sha256, dimensione, rami, ultimo giro
# Tiene le ultime RADAR_BACKUP_TIENI copie (predefinito 7) e cancella le più vecchie, solo file radar-*.bundle/manifest.
# Esce con errore (e non cancella nulla) se il bundle non supera `git bundle verify` o se manca un ramo atteso.
# Non legge né scrive segreti: copia solo ciò che è già nel repository.
set -euo pipefail

OUT="${1:?uso: bash backup.sh <cartella di uscita>}"
REMOTE="${RADAR_REMOTE:-https://github.com/andreagalanti91/radar}"
TIENI="${RADAR_BACKUP_TIENI:-7}"
[ "$TIENI" -ge 1 ] 2>/dev/null || TIENI=1          # almeno la copia appena fatta
RAMI_ATTESI="claude/vibrant-brahmagupta-fvv2gh claude/swing-strategy-review-5g3jul"
OGGI="$(date -u +%F)"
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
mkdir -p "$OUT"
LAVORO="$(mktemp -d)"
trap 'rm -rf "$LAVORO"' EXIT

git clone -q --mirror "$REMOTE" "$LAVORO/mirror.git"
for r in $RAMI_ATTESI; do
  git -C "$LAVORO/mirror.git" rev-parse -q --verify "refs/heads/$r" >/dev/null || { echo "ERRORE: ramo mancante $r" >&2; exit 1; }
done

# si scrive prima in un file temporaneo nella stessa cartella: la copia del giorno compare solo se è completa e verificata
B="$OUT/radar-$OGGI.bundle"
T="$OUT/.radar-$OGGI.bundle.tmp"
git -C "$LAVORO/mirror.git" bundle create -q "$T" --all
git -C "$LAVORO/mirror.git" bundle verify -q "$T" >/dev/null 2>&1 || { rm -f "$T"; echo "ERRORE: bundle non valido" >&2; exit 1; }
mv -f "$T" "$B"

M="$OUT/radar-$OGGI.manifest.txt"
{
  echo "Backup Radar del $OGGI (UTC $(date -u +%H:%M))"
  echo "origine: $REMOTE"
  echo "file: $(basename "$B")"
  echo "sha256: $(sha "$B")"
  echo "byte: $(wc -c < "$B" | tr -d ' ')"
  echo "commit totali: $(git -C "$LAVORO/mirror.git" rev-list --all --count)"
  echo "ultimo giro (data/state.json last_run): $(git -C "$LAVORO/mirror.git" show refs/heads/claude/vibrant-brahmagupta-fvv2gh:data/state.json 2>/dev/null | grep -o '"last_run": *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/' || true)"
  echo "rami:"
  git -C "$LAVORO/mirror.git" for-each-ref --format='  %(refname:short) %(objectname:short) %(committerdate:iso-strict)' refs/heads
  echo "ripristino: git clone radar-$OGGI.bundle radar && cd radar && git checkout claude/vibrant-brahmagupta-fvv2gh (vedi BACKUP.md)"
} > "$M"

# conservazione: le ultime $TIENI copie (i nomi con la data si ordinano da soli)
ELENCO="$(ls -1 "$OUT"/radar-????-??-??.bundle 2>/dev/null | sort || true)"
N="$(printf '%s\n' "$ELENCO" | grep -c . || true)"
if [ "$N" -gt "$TIENI" ]; then
  printf '%s\n' "$ELENCO" | head -n "$((N - TIENI))" | while read -r vecchio; do
    rm -f "$vecchio" "${vecchio%.bundle}.manifest.txt"
  done
fi
echo "OK $B"
