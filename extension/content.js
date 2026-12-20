/* GitHub 中文伴侣 · content script
 * 在 GitHub 仓库页侧栏注入中文导读卡（数据来自打包的 data/index.json）。
 * 约束：不修改 GitHub 原有 DOM，只 append 一个 <aside id="ghcn-card">；
 *      外部数据一律 textContent 注入，绝不拼 innerHTML。
 */
(function () {
  'use strict';

  var CARD_ID = 'ghcn-card';
  var INDEX_TTL_MS = 24 * 60 * 60 * 1000; // 24h 后尝试重新读取打包索引
  var debounceTimer = null;
  var cached = null; // { index, enabled }

  function repoPath() {
    var parts = location.pathname.split('/').filter(Boolean);
    if (parts.length < 2) return null;
    // 只看 /:owner/:repo 两段，排除 issues/pulls/tree 等子路径
    return (parts[0] + '/' + parts[1]).toLowerCase();
  }

  function isEnabled() {
    return chrome.storage.local.get('ghcn_enabled').then(function (r) {
      return r.ghcn_enabled !== false; // 默认开启
    });
  }

  function loadIndex() {
    return chrome.storage.local.get('ghcn_index').then(function (r) {
      var entry = r.ghcn_index;
      var now = Date.now();
      if (entry && entry.data && now - (entry.ts || 0) < INDEX_TTL_MS) {
        return entry.data;
      }
      return fetch(chrome.runtime.getURL('data/index.json'))
        .then(function (res) { return res.json(); })
        .then(function (data) {
          chrome.storage.local.set({ ghcn_index: { data: data, ts: now } });
          return data;
        })
        .catch(function (err) {
          console.warn('[GitHub 中文伴侣] 读索引失败，沿用旧缓存', err);
          return entry && entry.data ? entry.data : null;
        });
    });
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function renderFound(item) {
    var card = el('aside', 'ghcn-card');
    card.id = CARD_ID;

    var head = el('div', 'ghcn-head');
    head.appendChild(el('span', 'ghcn-logo', '中'));
    head.appendChild(el('strong', 'ghcn-title', '中文导读'));
    head.appendChild(el('span', 'ghcn-badge ghcn-badge-ok', '实测'));
    card.appendChild(head);

    card.appendChild(el('p', 'ghcn-tagline', item.title_cn || ''));

    if (item.for_who && item.for_who.length) {
      card.appendChild(el('div', 'ghcn-label', '适合谁'));
      var ul = el('ul', 'ghcn-list');
      item.for_who.forEach(function (s) {
        ul.appendChild(el('li', '', s));
      });
      card.appendChild(ul);
    }

    if (item.quickstart && item.quickstart.steps && item.quickstart.steps.length) {
      card.appendChild(el('div', 'ghcn-label', '5 分钟跑起来'));
      var ol = el('ol', 'ghcn-steps');
      item.quickstart.steps.forEach(function (s) {
        var li = el('li', '');
        li.appendChild(el('code', '', s));
        ol.appendChild(li);
      });
      card.appendChild(ol);
    }

    if (item.pitfalls && item.pitfalls.length) {
      card.appendChild(el('div', 'ghcn-label', '坑'));
      var pl = el('ul', 'ghcn-list ghcn-pitfalls');
      item.pitfalls.forEach(function (s) {
        pl.appendChild(el('li', '', s));
      });
      card.appendChild(pl);
    }

    var v = item.verified || {};
    var meta = '实测 ' + (v.date || '?') +
      (v.status ? ' · ' + v.status : '') +
      (v.minutes ? ' · ' + v.minutes + ' 分钟' : '') +
      (item.license ? ' · ' + item.license : '');
    card.appendChild(el('div', 'ghcn-meta', meta));

    var foot = el('div', 'ghcn-foot');
    var link = el('a', 'ghcn-link', '看完整条目 / 补充');
    link.href = 'https://github.com/guiguzi502/github-cn-lab/issues/new?title=' +
      encodeURIComponent('[新仓库] ' + item.repo) +
      '&labels=repo-submission';
    link.target = '_blank';
    link.rel = 'noopener';
    foot.appendChild(link);
    card.appendChild(foot);
    return card;
  }

  function renderNotFound(repo) {
    var card = el('aside', 'ghcn-card ghcn-card-miss');
    card.id = CARD_ID;

    var head = el('div', 'ghcn-head');
    head.appendChild(el('span', 'ghcn-logo', '中'));
    head.appendChild(el('strong', 'ghcn-title', '中文导读'));
    head.appendChild(el('span', 'ghcn-badge ghcn-badge-miss', '未收录'));
    card.appendChild(head);

    card.appendChild(el('p', 'ghcn-tagline', '这个仓库还没有中文实测条目。'));

    var foot = el('div', 'ghcn-foot');
    var link = el('a', 'ghcn-link', '提交一条实测 →');
    link.href = 'https://github.com/guiguzi502/github-cn-lab/issues/new?title=' +
      encodeURIComponent('[新仓库] ' + repo) +
      '&labels=repo-submission';
    link.target = '_blank';
    link.rel = 'noopener';
    foot.appendChild(link);
    card.appendChild(foot);
    return card;
  }

  function findHost() {
    var candidates = [
      'aside.Layout-sidebar',
      '.Layout-sidebar',
      '.repository-content',
      'main',
    ];
    for (var i = 0; i < candidates.length; i++) {
      var n = document.querySelector(candidates[i]);
      if (n) return n;
    }
    return document.body;
  }

  function removeCard() {
    var old = document.getElementById(CARD_ID);
    if (old && old.parentNode) old.parentNode.removeChild(old);
  }

  function inject() {
    if (window.__ghcn_disabled) return;
    var repo = repoPath();
    if (!repo) return;
    if (document.getElementById(CARD_ID)) return;

    Promise.all([loadIndex(), isEnabled()]).then(function (res) {
      var index = res[0];
      var enabled = res[1];
      if (!enabled || !index || !Array.isArray(index.items)) return;

      var item = null;
      for (var i = 0; i < index.items.length; i++) {
        if (String(index.items[i].repo || '').toLowerCase() === repo) {
          item = index.items[i];
          break;
        }
      }

      var host = findHost();
      var card = item ? renderFound(item) : renderNotFound(repo);
      card.setAttribute('data-repo', repo);
      try {
        host.insertBefore(card, host.firstChild);
      } catch (e) {
        document.body.appendChild(card);
      }
    }).catch(function (err) {
      console.warn('[GitHub 中文伴侣] 注入失败', err);
    });
  }

  // GitHub 现在是 Turbo SPA：页面切换不重新加载 JS，需监听 URL 变化
  function onNavigate() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(function () {
      var repo = repoPath();
      if (repo && document.getElementById(CARD_ID)) {
        // 同仓库内导航无需重复注入；跨仓库则重画
        var existing = document.getElementById(CARD_ID);
        var existingRepo = existing.getAttribute('data-repo');
        if (existingRepo === repo) return;
        removeCard();
      }
      inject();
    }, 200);
  }

  window.addEventListener('popstate', onNavigate);
  window.addEventListener('turbo:load', onNavigate);
  document.addEventListener('turbo:load', onNavigate);
  document.addEventListener('turbo:render', onNavigate);

  // Turbo SPA 导航会替换 main 内容而不重新跑脚本：
  // 一旦 <main> 被换掉、卡片消失，就补一次注入（不对整个 body 做 subtree 监听）。
  var lastMain = document.querySelector('main');
  if (lastMain && typeof MutationObserver !== 'undefined') {
    new MutationObserver(function () {
      if (document.querySelector('main') !== lastMain) {
        lastMain = document.querySelector('main');
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(inject, 250);
      }
    }).observe(document.body, { childList: true });
  }

  // 初始注入
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', inject);
  } else {
    inject();
  }
})();
