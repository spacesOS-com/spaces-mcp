// Receives Spaces event webhooks and checks each signature before acting.
//
//   SPACES_WEBHOOK_SECRET=... node webhook-server.mjs
//
// Register the URL once (the secret is in the answer, shown only once):
//   curl -X POST https://api.spacesos.com/v1/events/webhooks \
//     -H "Authorization: Bearer $SPACES_API_KEY" -H "content-type: application/json" \
//     -d '{"url":"https://your-host.example/spaces","events":["message.received","comment.received"]}'
//
// Header Spacesos-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>" with the secret>

import { createServer } from 'node:http';
import { verify } from './verify.mjs';

const SECRET = process.env.SPACES_WEBHOOK_SECRET;
if (!SECRET) throw new Error('Set SPACES_WEBHOOK_SECRET.');
const PORT = Number(process.env.PORT ?? 3000);
const seen = new Set(); // event ids already handled; use a database in production


createServer((req, res) => {
  const chunks = [];
  req.on('data', (c) => chunks.push(c));
  req.on('end', () => {
    const raw = Buffer.concat(chunks).toString('utf8');
    if (!verify(req.headers['spacesos-signature'], raw, SECRET)) {
      res.writeHead(401).end('bad signature');
      return;
    }
    res.writeHead(200).end('ok'); // answer within 5 seconds, then do the work

    const event = JSON.parse(raw);
    if (seen.has(event.id)) return; // a retry of an event already handled
    seen.add(event.id);

    if (event.type === 'message.received' && !event.data.message.is_sender) {
      console.log(`[${event.channel}] ${event.data.message.sender?.name}: ${event.data.message.text}`);
      // Hand it to your agent here, then reply with POST /v1/messaging/accounts/{account_id}/chats/{chat_id}/messages
    }
  });
}).listen(PORT, () => console.log(`Listening on :${PORT}`));
