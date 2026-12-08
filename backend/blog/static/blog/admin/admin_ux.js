(function () {
  'use strict';

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
  }

  function initCopyButtons() {
    document.addEventListener('click', async function (event) {
      const btn = event.target.closest('[data-copy-text]');
      if (!btn) return;
      event.preventDefault();
      event.stopPropagation();
      const text = btn.getAttribute('data-copy-text') || '';
      const original = btn.dataset.originalLabel || btn.textContent;
      btn.dataset.originalLabel = original;
      try {
        await copyText(text);
        btn.classList.add('is-copied');
        btn.textContent = '已复制 ✓';
        window.clearTimeout(btn._copyTimer);
        btn._copyTimer = window.setTimeout(function () {
          btn.classList.remove('is-copied');
          btn.textContent = original;
        }, 1600);
      } catch (_) {
        btn.textContent = '复制失败';
      }
    });
  }

  function initThumbLightbox() {
    let overlay = null;
    function close() {
      if (overlay) overlay.hidden = true;
    }
    function open(src, alt) {
      if (!overlay) {
        overlay = document.createElement('div');
        overlay.className = 'ec-lightbox';
        overlay.innerHTML = '<img alt="" />';
        overlay.addEventListener('click', close);
        document.body.appendChild(overlay);
        document.addEventListener('keydown', function (e) {
          if (e.key === 'Escape') close();
        });
      }
      const img = overlay.querySelector('img');
      img.src = src;
      img.alt = alt || '';
      overlay.hidden = false;
    }
    document.addEventListener('click', function (event) {
      const thumb = event.target.closest('.ec-thumb[data-full-src]');
      if (!thumb) return;
      event.preventDefault();
      event.stopPropagation();
      open(thumb.getAttribute('data-full-src'), thumb.getAttribute('alt'));
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initCopyButtons();
      initThumbLightbox();
    });
  } else {
    initCopyButtons();
    initThumbLightbox();
  }
})();
