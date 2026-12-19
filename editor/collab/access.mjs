// Watch idle sockets too. A change of identity, role or room ends this connection.
export function watchAccess(ws, uid, authorize, role = 'author', room = undefined) {
  async function check() {
    try {
      const current = await authorize();
      if (current.uid === uid && current.role === role && current.room === room &&
          (role === 'author' || (role === 'co_writer' && room))) return true;
    } catch { /* An unavailable authority also ends access. */ }
    ws.terminate();
    return false;
  }
  let checking = false;
  const timer = setInterval(async () => {
    if (checking) return;
    checking = true;
    await check();
    checking = false;
  }, 1000);
  ws.once('close', () => clearInterval(timer));
  return check;
}

// Validate each incoming draft frame before Yjs applies or broadcasts it.
// Pause the stream and serialize any frames already buffered by ws.
export function receiveDraft(ws, check, receive) {
  let pending = Promise.resolve();
  ws.on('message', (data, binary) => {
    ws.pause();
    const frame = pending.then(async () => {
      if (ws.readyState === 1 && await check() && ws.readyState === 1) receive(data, binary);
      if (ws.readyState === 1 && pending === frame) ws.resume();
    }).catch(() => ws.terminate());
    pending = frame;
  });
}
