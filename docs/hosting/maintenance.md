# Updates and maintenance

All commands below are typed on the server after connecting (see [Oracle Part 4](oracle-free.md#part-4-install-reelforge-one-command)).

| Task | Command |
|---|---|
| **Update** to the newest version (keeps videos, keys, settings) | `~/reelforge/deploy/update.sh` |
| Check that it's running | `curl -s https://$(grep DOMAIN ~/reelforge/deploy/.env \| cut -d= -f2)/api/health` (shows `"ok":true`) |
| See the address and token again | `cat ~/reelforge/deploy/.env` |
| Restart | `cd ~/reelforge/deploy && sudo docker compose restart` |
| View recent logs | `cd ~/reelforge/deploy && sudo docker compose logs --tail 100 engine` |
| **Change the access token** (logs out all phones) | edit `~/reelforge/deploy/.env` (`nano`), change `REELFORGE_API_TOKEN`, then restart |
| Free up disk space (delete old videos) | in the app: Library → open a project → trash icon |
| Back up everything | `sudo docker run --rm -v deploy_reelforge-data:/d -v $HOME:/b alpine tar czf /b/reelforge-backup.tgz -C /d .` |

## Staying within free limits

- **Oracle Always Free:** don't create extra servers beyond the free allowance (4 OCPU / 24 GB in total). Oracle may reclaim *idle* free servers; regular use keeps it active.
- **AI keys:** each free key has daily limits. Adding several (Gemini + Groq + Cerebras) lets the app spread the work.
- **Disk:** the free server has about 45 GB of disk. A 1-minute video is about 20 MB; delete old projects now and then.
