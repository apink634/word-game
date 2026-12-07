# Put Word Chain online (word.anncarlos.me)

Runs the game as one container behind the server's **existing** Traefik, the same
way as DiabetesSourced. It starts no new proxy, opens no new ports and doesn't touch
my other sites. The secret key lives only in `deploy/wordgame.env` on the server.

## 0 · DNS

`nslookup word.anncarlos.me` should answer `167.172.158.254`. If not, add an **A record**
`word` → `167.172.158.254` where the `rag` and `calc` records are, then wait a few minutes.

## 1 · On the server

```bash
ssh -o ServerAliveInterval=30 deploy@167.172.158.254
git clone https://github.com/apink634/word-game.git ~/word-game
cd ~/word-game
printf 'APP_HOST=word.anncarlos.me\nTRAEFIK_NETWORK=hosting-web\n' > .env
cp deploy/wordgame.env.example deploy/wordgame.env
python3 -c "import secrets; print(secrets.token_hex(32))"   # copy the output
nano deploy/wordgame.env                                     # paste it after WORDGAME_SECRET_KEY=
chmod 600 .env deploy/wordgame.env
docker compose up -d --build
docker compose ps                                            # wait for (healthy)
```

## 2 · Check

1. Open https://word.anncarlos.me and check for the HTTPS lock.
2. Sign up, play a chain, finish it, and see it in your history.
3. `docker compose restart wordgame`, log in again: your history is still there
   (it's in the `wordgame-data` volume).

## Updating later

```bash
cd ~/word-game && git pull && docker compose up -d --build
```

## If something fails

- `docker compose ps` says unhealthy: `docker compose logs --tail 50 wordgame`.
- Traefik shows 404: DNS isn't ready, or the network name in `.env` is wrong
  (`docker network ls` shows the real one, as for DiabetesSourced).
