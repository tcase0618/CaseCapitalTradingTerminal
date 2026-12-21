# Moving the terminal to HTTPS (free)

Domain: `129-121-101-96.sslip.io` already resolves to the VPS, with no signup.
DuckDNS is the fallback. Certificate: Let's Encrypt via certbot, auto-renewed.
Run these on the VPS after the market close. Replace `DOMAIN` everywhere.

## 0. Before anything

- Rotate the Telegram bot token (it is in this public repo's history):
  BotFather → `/revoke` → pick the bot → put the new token in `backend/.env`.
- Deploy a build that contains the same-origin frontend fix (commit
  "Frontend: call same-origin /api in browser builds"). Older bundles call
  `http://129.121.101.96/api` directly and break under HTTPS. Build with
  `REACT_APP_BACKEND_URL` empty (CI does this by default).

## 1. Check the basics

```bash
dig +short DOMAIN                        # must print 129.121.101.96
sudo ufw status                          # 'Nginx Full' (80 + 443) and OpenSSH only
sudo ss -tlnp | grep -E ':5432|:8001'    # both must show 127.0.0.1 only
```

## 2. Serve the ACME challenge over HTTP

```bash
cd /opt/case-capital/stock-intel
sudo apt-get install -y certbot
sudo mkdir -p /var/www/letsencrypt
sudo cp deploy/vps/nginx-case-capital.conf /etc/nginx/sites-available/case-capital-terminal
sudo nginx -t && sudo systemctl reload nginx
```

## 3. Get the certificate

This step accepts the Let's Encrypt subscriber agreement, so read it first.

```bash
sudo certbot certonly --webroot -w /var/www/letsencrypt -d DOMAIN -m YOUR_EMAIL --no-eff-email
```

## 4. Switch nginx to HTTPS

```bash
sed 's/YOUR_DOMAIN/DOMAIN/g' deploy/vps/nginx-case-capital-https.conf \
  | sudo tee /etc/nginx/sites-available/case-capital-terminal >/dev/null
sudo nginx -t && sudo systemctl reload nginx
printf '#!/bin/sh\nsystemctl reload nginx\n' | sudo tee /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh >/dev/null
sudo chmod 755 /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
sudo certbot renew --dry-run
```

After this, `http://129.121.101.96` stops answering on purpose: plaintext
never reaches the terminal. Use `https://DOMAIN`.

## 5. Backend settings (`backend/.env`)

```bash
python3 -c "import secrets;print(secrets.token_urlsafe(48))"   # run twice: session + webhook secrets
python3 -c "import hashlib,getpass;print(hashlib.sha256(('case-capital:'+getpass.getpass()).encode()).hexdigest())"
```

```
PUBLIC_BASE_URL=https://DOMAIN
CORS_ORIGINS=https://DOMAIN          # keep any desktop app origin you already list
TERMINAL_ACCESS_CODE_HASH=<hash of a new 20+ char passphrase>
TERMINAL_ACCESS_CODE=                # remove the plain code
TERMINAL_SESSION_SECRET=<first random value>
TERMINAL_SESSION_MAX_AGE_SECONDS=43200
TELEGRAM_WEBHOOK_SECRET=<second random value>
PREVIEW_ENABLED=false
```

```bash
sudo systemctl restart case-capital-terminal
```

On restart the backend registers the Telegram webhook with the secret.

## 6. Verify

```bash
curl -sI https://DOMAIN/ | grep -iE '^HTTP|strict-transport'            # 200 + HSTS
curl -s -o /dev/null -w '%{http_code}\n' http://DOMAIN/                 # 301
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://DOMAIN/api/scan/run           # 403
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://DOMAIN/api/telegram/webhook \
  -H 'Content-Type: application/json' -d '{}'                           # 403
journalctl -u case-capital-terminal --since '5 min ago' | grep -i webhook
```

Check the deployment flags (every check should read `"ok": true`):

```bash
read -rs -p 'Access code: ' CODE; echo
TOKEN=$(curl -s -X POST https://DOMAIN/api/auth/login -H 'Content-Type: application/json' \
  -d "{\"code\": \"$CODE\"}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])'); unset CODE
curl -s https://DOMAIN/api/admin/config/validation -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

Then log in at `https://DOMAIN` and send `/help` to the bot.

## 7. Later

- After a week without problems, raise HSTS in the nginx file to
  `max-age=31536000` and reload.
- Desktop app: rebuild it with `REACT_APP_BACKEND_URL=https://DOMAIN`; the
  old build points at the plain-http IP.
