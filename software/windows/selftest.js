addEventListener('load', async () => {
  const out = [], $ = s => document.querySelector(s), wait = async (f, what) => { for (let i = 0; i < 600; i++) { if (f()) return; await new Promise(r => setTimeout(r, 100)); } throw Error('timed out: ' + what); };
  addEventListener('error', e => out.push('PAGE ERROR ' + e.message));
  try {
    await wait(() => $('#hear button'), 'first comparison'); out.push('verdict: ' + $('#vWord').textContent);
    out.push('note from last run: ' + ($('#note').value || 'none'));
    $('#sounds [data-test=digi]').click(); await new Promise(r => setTimeout(r, 700)); out.push('player: ' + $('#nowTime').textContent); $('#play').click();
    $('#note').value = 'saved by selftest'; $('#note').dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 1200));
    $('#t-catalogue').click(); await wait(() => document.querySelectorAll('#matrix td button').length >= 15, 'catalogue'); out.push('chips: ' + document.querySelectorAll('#list tr').length);
    $('#t-compare').click(); out.push('window: ' + innerWidth + 'x' + innerHeight, out.some(x => x.startsWith('PAGE ERROR')) ? 'FAIL' : 'OK');
  } catch (e) { out.push('FAIL ' + e.message); }
  window.report(out.join('\n'));
});
