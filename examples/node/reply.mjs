// Replies in one chat.
//
//   SPACES_API_KEY=spc_live_... node reply.mjs <account_id> <chat_id> "Thanks, we open at 9."
//
// Every send carries an Idempotency-Key. A retry with the same key never sends twice, so it is safe
// to retry after a timeout. 201 means sent, 202 means held for a person to approve, 200 is a replay.

import { randomUUID } from 'node:crypto';

const API = process.env.SPACES_API_URL ?? 'https://api.spacesos.com/v1';
const KEY = process.env.SPACES_API_KEY;
const [accountId, chatId, text] = process.argv.slice(2);
if (!KEY || !accountId || !chatId || !text) {
  console.error('Usage: SPACES_API_KEY=... node reply.mjs <account_id> <chat_id> "text"');
  process.exit(1);
}

const idempotencyKey = randomUUID();
const url = `${API}/messaging/accounts/${encodeURIComponent(accountId)}/chats/${encodeURIComponent(chatId)}/messages`;

for (let attempt = 1; attempt <= 3; attempt++) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { authorization: `Bearer ${KEY}`, 'content-type': 'application/json', 'idempotency-key': idempotencyKey },
    body: JSON.stringify({ text }),
  }).catch(() => null);

  if (res && res.ok) {
    console.log(res.status === 202 ? 'Held for approval in the Spaces inbox.' : 'Sent.');
    console.log(await res.json());
    process.exit(0);
  }
  if (res && res.status !== 429 && res.status < 500) {
    // Errors explain themselves: code, error and next_step.
    console.error(res.status, await res.json());
    process.exit(1);
  }
  const wait = Number(res?.headers.get('retry-after') ?? attempt * 2);
  await new Promise((r) => setTimeout(r, wait * 1000));
}
console.error('Gave up after 3 tries. Running it again with the same key would not send twice.');
process.exit(1);
