// Waits for new messages on every connected account and prints them.
// GET /v1/events returns at once when something is waiting, and otherwise holds the request open
// for up to 50 seconds, so this loop never polls the platforms.
//
//   SPACES_API_KEY=spc_live_... node watch-messages.mjs

const API = process.env.SPACES_API_URL ?? 'https://api.spacesos.com/v1';
const KEY = process.env.SPACES_API_KEY;
if (!KEY) throw new Error('Set SPACES_API_KEY (from app.spacesos.com, Settings, API keys).');

let after = 'now'; // skip the backlog; drop this to replay the last 24 hours

for (;;) {
  const url = new URL(`${API}/events`);
  url.searchParams.set('after', after);
  url.searchParams.set('wait', '50');
  url.searchParams.set('types', 'message.received,comment.received');

  const res = await fetch(url, { headers: { authorization: `Bearer ${KEY}` } });
  if (res.status === 429) {
    const wait = Number(res.headers.get('retry-after') ?? 5);
    await new Promise((r) => setTimeout(r, wait * 1000));
    continue;
  }
  if (!res.ok) throw new Error(`Spaces answered ${res.status}: ${await res.text()}`);

  const body = await res.json();
  for (const e of body.events) {
    if (e.type === 'message.received' && !e.data.message.is_sender) {
      console.log(`[${e.channel}] ${e.data.message.sender?.name ?? 'someone'}: ${e.data.message.text ?? '(attachment)'}`);
      console.log(`  reply with: node reply.mjs ${e.account_id} ${e.data.chat_id} "Your answer"`);
    } else if (e.type === 'comment.received') {
      console.log(`[${e.channel}] comment from ${e.data.comment.author_name}: ${e.data.comment.text}`);
    }
  }
  after = body.next_cursor ?? after;
}
