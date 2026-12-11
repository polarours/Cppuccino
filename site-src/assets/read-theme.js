(function () {
  'use strict';

  var THEME_KEY = 'cppuccino-read-theme';
  var LOCALES = [
    { code: 'en', label: 'English', short: 'EN', path: 'en/' },
    { code: 'zh', label: '中文', short: '中文', path: 'zh/' },
    { code: 'ko', label: '한국어', short: 'KO', path: 'ko/' },
    { code: 'ja', label: '日本語', short: 'JA', path: 'ja/' },
    { code: 'fr', label: 'Français', short: 'FR', path: 'fr/' }
  ];
  var THEMES = [
    { key: 'light', icon: '☀', section: 'mode' },
    { key: 'dark', icon: '☾', section: 'mode' },
    { key: 'arcade', icon: '✦', section: 'skin' },
    { key: 'retro', icon: '▤', section: 'skin' }
  ];
  var THEME_TEXT = {
    en: { light: 'Light', dark: 'Dark', arcade: 'Arcade', retro: 'Retro', mode: 'Mode', skin: 'Skin' },
    zh: { light: '亮色', dark: '暗色', arcade: 'Arcade', retro: 'Retro', mode: '模式', skin: '皮肤' },
    ko: { light: '밝게', dark: '어둡게', arcade: 'Arcade', retro: 'Retro', mode: '모드', skin: '스킨' },
    ja: { light: 'ライト', dark: 'ダーク', arcade: 'Arcade', retro: 'Retro', mode: 'モード', skin: 'スキン' },
    fr: { light: 'Clair', dark: 'Sombre', arcade: 'Arcade', retro: 'Retro', mode: 'Mode', skin: 'Style' }
  };

  var currentTheme = 'light';
  var openButton = null;

  try {
    var saved = localStorage.getItem(THEME_KEY);
    // Old versions stored skin names. Cappuccino was the old light mode.
    if (saved === 'cappuccino') saved = 'light';
    if (THEMES.some(function (theme) { return theme.key === saved; })) {
      currentTheme = saved;
    }
  } catch (_) {}

  function decodePath() {
    try {
      return decodeURIComponent(window.location.pathname);
    } catch (_) {
      return window.location.pathname;
    }
  }

  function activeLocale() {
    var path = decodePath();
    if (path.indexOf('/ko/') !== -1) return 'ko';
    if (path.indexOf('/ja/') !== -1) return 'ja';
    if (path.indexOf('/fr/') !== -1) return 'fr';
    if (path.indexOf('/zh/') !== -1 ||
        path.indexOf('/中文版/') !== -1 ||
        /\/zh$/.test(path)) return 'zh';
    return 'en';
  }

  function syncNavLocale() {
    var locale = activeLocale();
    var items = document.querySelectorAll(
      '.md-sidebar--primary .md-nav__item--nested'
    );
    Array.prototype.forEach.call(items, function (item) {
      var label = item.querySelector('label.md-nav__link .md-ellipsis');
      if (!label) return;
      var name = label.textContent.trim();
      var hide = (name === 'English' && locale !== 'en') ||
                 (name === '中文' && locale !== 'zh');
      item.classList.toggle('site-nav-hidden', hide);
    });
  }

  function resultLocale(href) {
    var path;
    try {
      path = decodeURIComponent(new URL(href, window.location.href).pathname);
    } catch (_) {
      path = href || '';
    }
    if (path.indexOf('/中文版/') !== -1 ||
        path.indexOf('/zh/') !== -1 ||
        /\/zh$/.test(path)) return 'zh';
    if (path.indexOf('/ko/') !== -1) return 'ko';
    if (path.indexOf('/ja/') !== -1) return 'ja';
    if (path.indexOf('/fr/') !== -1) return 'fr';
    return 'en';
  }

  function syncSearchLocale() {
    var locale = activeLocale();
    var target = (locale === 'en' || locale === 'zh') ? locale : 'en';
    var items = document.querySelectorAll(
      '.md-search-result__list > li.md-search-result__item'
    );
    if (!items.length) return;
    var visible = 0;
    Array.prototype.forEach.call(items, function (item) {
      var link = item.querySelector('a.md-search-result__link');
      if (!link) return;
      var hide = resultLocale(link.getAttribute('href')) !== target;
      item.classList.toggle('site-search-hidden', hide);
      if (!hide) visible += 1;
    });
    var meta = document.querySelector('.md-search-result__meta');
    if (meta) {
      var count = visible + ' matching document' +
        (visible === 1 ? '' : 's');
      if (meta.textContent !== count) meta.textContent = count;
    }
  }

  function observeSearch() {
    var result = document.querySelector('.md-search-result');
    if (!result) return;
    if (result.dataset.localeObserver !== 'true') {
      new MutationObserver(syncSearchLocale).observe(result, {
        childList: true,
        subtree: true
      });
      result.dataset.localeObserver = 'true';
    }
    syncSearchLocale();
  }

  function siteRoot() {
    var logo = document.querySelector('.md-header__button.md-logo');
    var href = logo ? logo.getAttribute('href') : null;
    return new URL(href || '.', window.location.href);
  }

  function themeFor(key) {
    for (var index = 0; index < THEMES.length; index += 1) {
      if (THEMES[index].key === key) return THEMES[index];
    }
    return THEMES[0];
  }

  function themeText() {
    return THEME_TEXT[activeLocale()] || THEME_TEXT.en;
  }

  function closeMenus(restoreFocus) {
    var controls = document.querySelector('.site-controls');
    if (!controls) return;
    Array.prototype.forEach.call(
      controls.querySelectorAll('.site-control__menu'),
      function (menu) {
        menu.dataset.open = 'false';
        menu.setAttribute('aria-hidden', 'true');
      }
    );
    Array.prototype.forEach.call(
      controls.querySelectorAll('.site-control__button'),
      function (button) { button.setAttribute('aria-expanded', 'false'); }
    );
    if (restoreFocus && openButton) openButton.focus();
    openButton = null;
  }

  function toggleMenu(button, menu) {
    var willOpen = menu.dataset.open !== 'true';
    closeMenus(false);
    if (willOpen) {
      menu.dataset.open = 'true';
      menu.setAttribute('aria-hidden', 'false');
      button.setAttribute('aria-expanded', 'true');
      openButton = button;
      var first = menu.querySelector('.site-control__option');
      if (first && typeof first.focus === 'function') first.focus();
    }
  }

  function makeButton(className, label) {
    var button = document.createElement('button');
    button.type = 'button';
    button.className = className;
    button.setAttribute('aria-haspopup', 'menu');
    button.setAttribute('aria-expanded', 'false');
    button.setAttribute('aria-label', label);
    return button;
  }

  function makeOption(tag, text) {
    var option = document.createElement(tag);
    option.className = 'site-control__option';
    option.setAttribute('role', 'menuitem');
    option.textContent = text;
    return option;
  }

  function buildLocaleControl(root) {
    var control = document.createElement('div');
    control.className = 'site-control site-control--locale';

    var button = makeButton('site-control__button', 'Language');
    button.innerHTML = '<span class="site-control__icon" aria-hidden="true">◉</span>' +
      '<span class="site-control__label">EN</span>' +
      '<span class="site-control__chevron" aria-hidden="true">▾</span>';

    var menu = document.createElement('div');
    menu.className = 'site-control__menu';
    menu.setAttribute('role', 'menu');
    menu.dataset.open = 'false';
    menu.setAttribute('aria-hidden', 'true');

    LOCALES.forEach(function (locale) {
      var option = makeOption('a', locale.label);
      var target = new URL(locale.path, root);
      option.href = target.href;
      option.setAttribute('hreflang', locale.code);
      option.setAttribute('lang', locale.code === 'zh' ? 'zh-CN' : locale.code);
      option.dataset.locale = locale.code;
      option.addEventListener('click', function () { closeMenus(false); });
      menu.appendChild(option);
    });

    button.addEventListener('click', function (event) {
      event.stopPropagation();
      toggleMenu(button, menu);
    });
    control.appendChild(button);
    control.appendChild(menu);
    return control;
  }

  function buildThemeControl() {
    var control = document.createElement('div');
    control.className = 'site-control site-control--theme';

    var button = makeButton('site-control__button', 'Theme');
    button.dataset.siteThemeButton = 'true';
    button.innerHTML = '<span class="site-control__icon" aria-hidden="true">☀</span>' +
      '<span class="site-control__label">' + themeText().light + '</span>' +
      '<span class="site-control__chevron" aria-hidden="true">▾</span>';

    var menu = document.createElement('div');
    menu.className = 'site-control__menu';
    menu.setAttribute('role', 'menu');
    menu.dataset.open = 'false';
    menu.setAttribute('aria-hidden', 'true');

    var section = 'mode';
    THEMES.forEach(function (theme) {
      if (theme.section !== section) {
        var separator = document.createElement('div');
        separator.className = 'site-control__section';
        separator.dataset.themeSection = theme.section;
        separator.textContent = themeText()[theme.section];
        menu.appendChild(separator);
        section = theme.section;
      }
      var option = makeOption('button', themeText()[theme.key]);
      option.dataset.theme = theme.key;
      option.setAttribute('aria-checked', 'false');
      option.addEventListener('click', function () {
        currentTheme = theme.key;
        applyTheme();
        closeMenus(false);
      });
      menu.appendChild(option);
    });

    button.addEventListener('click', function (event) {
      event.stopPropagation();
      toggleMenu(button, menu);
    });
    control.appendChild(button);
    control.appendChild(menu);
    return control;
  }

  function applyTheme() {
    var theme = themeFor(currentTheme);
    document.documentElement.dataset.readTheme = theme.key;
    try { localStorage.setItem(THEME_KEY, theme.key); } catch (_) {}
    var controls = document.querySelector('.site-controls');
    if (!controls) return;
    var button = controls.querySelector('[data-site-theme-button]');
    if (button) {
      var icon = button.querySelector('.site-control__icon');
      var label = button.querySelector('.site-control__label');
      if (icon) icon.textContent = theme.icon;
      if (label) label.textContent = themeText()[theme.key];
      button.setAttribute('aria-label', 'Theme: ' + themeText()[theme.key]);
    }
    Array.prototype.forEach.call(
      controls.querySelectorAll('[data-theme]'),
      function (option) {
        option.textContent = themeText()[option.dataset.theme];
        option.setAttribute('aria-checked',
          option.dataset.theme === theme.key ? 'true' : 'false');
      }
    );
    Array.prototype.forEach.call(
      controls.querySelectorAll('.site-control__section'),
      function (section) {
        section.textContent = themeText()[section.dataset.themeSection];
      }
    );
  }

  function syncControls() {
    var controls = document.querySelector('.site-controls');
    if (!controls) return;
    var locale = activeLocale();
    var label = controls.querySelector('.site-control--locale .site-control__label');
    if (label) {
      var entry = LOCALES.filter(function (item) { return item.code === locale; })[0];
      label.textContent = entry ? entry.short : 'EN';
      var button = controls.querySelector('.site-control--locale .site-control__button');
      if (button) button.setAttribute('aria-label', 'Language: ' + (entry ? entry.label : 'English'));
    }
    Array.prototype.forEach.call(
      controls.querySelectorAll('[data-locale]'),
      function (option) {
        if (option.dataset.locale === locale) {
          option.setAttribute('aria-current', 'true');
        } else {
          option.removeAttribute('aria-current');
        }
      }
    );
    applyTheme();
  }

  function init() {
    var header = document.querySelector('.md-header__inner') ||
                 document.querySelector('.md-header');
    if (!header) return;

    var path = decodePath();
    if (path === '/' || path === '/Cppuccino/') {
      document.body.classList.add('site-home');
    }

    var controls = header.querySelector('.site-controls');
    if (!controls) {
      controls = document.createElement('div');
      controls.className = 'site-controls';
      controls.appendChild(buildLocaleControl(siteRoot()));
      controls.appendChild(buildThemeControl());
      var source = header.querySelector('.md-header__source');
      header.insertBefore(controls, source || null);
    }
    syncControls();
    syncNavLocale();
    observeSearch();
  }

  document.addEventListener('click', function (event) {
    if (!event.target.closest('.site-control')) closeMenus(false);
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') closeMenus(true);
  });

  init();
  if (window.document$) window.document$.subscribe(init);
})();
