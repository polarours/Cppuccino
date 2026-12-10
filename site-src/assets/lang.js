// Keep <html lang> in step with the page the reader is actually viewing.
// MkDocs uses one theme language for the whole site, so Chinese pages need
// this correction; Material's instant navigation also needs it after a swap.
// The interface now has Korean, Japanese and French entry pages too.
(function () {
  'use strict';

  function currentLocale() {
    var path = window.location.pathname;
    // Browsers expose non-ASCII path segments percent-encoded. Decode first,
    // otherwise a page such as /docs/中文版/ never matches the Chinese test.
    try {
      path = decodeURIComponent(path);
    } catch (_) {}
    if (path.indexOf('/ko/') !== -1) return 'ko';
    if (path.indexOf('/ja/') !== -1) return 'ja';
    if (path.indexOf('/fr/') !== -1) return 'fr';
    if (path.indexOf('/zh/') !== -1 ||
        path.indexOf('/中文版/') !== -1 ||
        /\/zh$/.test(path)) return 'zh-CN';
    return 'en';
  }

  function apply() {
    document.documentElement.lang = currentLocale();
  }

  apply();

  if (window.document$ && typeof window.document$.subscribe === 'function') {
    window.document$.subscribe(apply);
  } else {
    document.addEventListener('DOMContentLoaded', apply);
  }
})();
