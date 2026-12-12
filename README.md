# Titan Esports BD Support Bot

## Files
- `main.py`: Telegram Business first-message auto-reply worker
- `requirements.txt`: Python dependency

## Render
Create a **Background Worker** from this GitHub repository.

Build command:
`pip install -r requirements.txt`

Start command:
`python main.py`

Environment variables:
- `BOT_TOKEN`: fresh token from @BotFather (never commit it)
- `DATABASE_PATH`: `/var/data/users.db`

Attach a Render Persistent Disk mounted at `/var/data` if you need user history
to survive deploys/restarts. Persistent disks may require a paid Render plan.

## Telegram setup
The bot must support Telegram Business and be connected to the account through
Telegram Settings > Chat Automation. Grant the required permission to receive
business messages and reply (`can_reply`).

## Important limitations
- This code replies only to a user's first message observed after its database
  starts tracking them. It cannot automatically identify people who chatted
  with the account before deployment. Add those user IDs to `replied_users`
  before going live if they must be treated as existing users.
- The database key is Telegram user ID, so a user gets at most one successful
  first-contact auto-reply.
- Do not run another polling process or webhook consumer with this same bot token.
- Revoke any bot token that was pasted into chats, then set the new token only
  as Render's `BOT_TOKEN` environment variable.
