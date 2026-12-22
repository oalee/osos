// Mount the editor controls with the responses from the in-memory Store.
async function mount(data, el, showModal) {
  const ui = (s, ...values) => typeof s === 'string' ? s : String.raw(s, ...values);
  const S = { id: 'paper', version: 'fixture' };
  const flushSave = async () => true;
  const setThreads = () => {};
  const openChanges = () => {};
  const closeModal = () => {};
  const toast = (message, type) => { if (type === 'err') throw Error(message); };
  const api = async path => path === 'api/ai-review' ? data : { threads: [] };
  // INSERT CONTROL
  if (data.plan) {
    const panel = gitPanel(el, ui, data.link, async (source, preview) => {
      if (source !== 'copy' || (preview && preview !== data.plan.preview)) throw Error('Wrong preview');
      return preview ? { version: 'saved' } : data.plan;
    });
    panel.setAttribute('open', '');
    return panel;
  }
  await requestAIReview();
}
