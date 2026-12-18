// Check idle sockets too. An unavailable authority ends access.
export function watchAccess(ws, uid, authorize) {
  let checking = false;
  const timer = setInterval(async () => {
    if (checking) return;
    checking = true;
    try {
      const current = await authorize();
      if (current.uid !== uid || current.role !== 'author') ws.terminate();
    } catch {
      ws.terminate();
    } finally {
      checking = false;
    }
  }, 1000);
  ws.once('close', () => clearInterval(timer));
}
