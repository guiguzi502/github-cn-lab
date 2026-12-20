(function () {
  'use strict';

  var toggle = document.getElementById('toggle');
  var countEl = document.getElementById('count');
  var updatedEl = document.getElementById('updated');
  var msg = document.getElementById('msg');

  function setMsg(text) { msg.textContent = text || ''; }

  function renderIndex(entry) {
    if (entry && entry.data) {
      countEl.textContent = entry.data.count != null ? entry.data.count : (entry.data.items || []).length;
      var ts = entry.ts ? new Date(entry.ts) : null;
      updatedEl.textContent = ts ? ('更新于 ' + ts.toLocaleString('zh-CN')) : '';
    } else {
      countEl.textContent = '-';
      updatedEl.textContent = '';
    }
  }

  chrome.storage.local.get(['ghcn_enabled', 'ghcn_index'], function (r) {
    toggle.checked = r.ghcn_enabled !== false;
    renderIndex(r.ghcn_index);
  });

  toggle.addEventListener('change', function () {
    chrome.storage.local.set({ ghcn_enabled: toggle.checked }, function () {
      setMsg(toggle.checked ? '已开启' : '已关闭，刷新 GitHub 页面生效');
    });
  });

  document.getElementById('refresh').addEventListener('click', function () {
    fetch(chrome.runtime.getURL('data/index.json'))
      .then(function (res) { return res.json(); })
      .then(function (data) {
        return chrome.storage.local.set({ ghcn_index: { data: data, ts: Date.now() } });
      })
      .then(function () {
        return chrome.storage.local.get('ghcn_index');
      })
      .then(function (r) {
        renderIndex(r.ghcn_index);
        setMsg('索引已更新');
      })
      .catch(function (e) { setMsg('更新失败：' + e.message); });
  });

  document.getElementById('clear').addEventListener('click', function () {
    chrome.storage.local.remove('ghcn_index', function () {
      renderIndex(null);
      setMsg('缓存已清空，下次打开仓库页会重新读取');
    });
  });
})();
