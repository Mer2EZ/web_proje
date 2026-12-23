#!/usr/bin/env bash

set -euo pipefail

mkdir -p "$(dirname "$0")/certs"

openssl req -x509 -newkey rsa:2048 -nodes \
  -keyout "$(dirname "$0")/certs/anahtar.pem" \
  -out "$(dirname "$0")/certs/sertifika.pem" \
  -days 365 -subj "/CN=localhost"

echo "Oluşturuldu: nginx/certs/anahtar.pem, nginx/certs/sertifika.pem (365 gün geçerli, YALNIZCA yerel deneme içindir)"
