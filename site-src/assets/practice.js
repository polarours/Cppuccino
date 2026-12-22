(function () {
  'use strict';

  var STORE = 'cppuccino-practice-v1';
  var LANG_KEY = 'cppuccino-practice-lang';
  var THEME_KEY = 'cppuccino-practice-theme';

  var TEXT = {
    en: {
      eyebrow: 'PRACTICE ZONE · SAVE YOUR RUN',
      title: 'PRACTICE ZONE',
      sub: 'Work through real projects, tick off each lab, and keep a local save. Finish a project to unlock its source download.',
      hudProjects: 'PROJECTS',
      hudExercises: 'EXERCISES',
      hudArchive: 'ARCHIVE',
      hudStatus: 'STATUS',
      projectsTitle: 'PROJECT CARTRIDGES',
      projectsHint: 'Each cartridge is a real project from the Cppuccino shelf. Progress stays in this browser.',
      kicker: 'PROJECT // SYSTEMS',
      kickerPlanned: 'PROJECT // PLANNED',
      saveTitle: 'SAVE ROOM',
      saveSub: 'Your progress is saved automatically in this browser. Export a JSON archive to move it to another browser; import it to restore it.',
      export: 'EXPORT SAVE ↓',
      import: 'IMPORT SAVE ↑',
      reset: 'RESET',
      footer: 'Progress is local to this browser. No account, no server, no leaderboard.',
      back: 'Back to the notebook →',
      ready: 'READY',
      complete: 'COMPLETE',
      planned: 'PLANNED',
      local: 'LOCAL',
      memory: 'MEMORY',
      labs: 'LABS',
      systems: 'SYSTEMS',
      plannedNote: 'The next project will appear here.',
      readme: 'README ↗',
      exercises: 'EXERCISES ↗',
      repo: 'REPO ↗',
      open: 'OPEN ↗',
      locked: 'DOWNLOAD AFTER {done}/{total}',
      unlock: 'DOWNLOAD ZIP ↓',
      progress: '{done} / {total}',
      saved: 'Saved locally.',
      savedAt: 'Last saved: {time}',
      storageUnavailable: 'Local storage unavailable. Use Export Save to keep a copy.',
      exportDone: 'Save file exported.',
      importDone: 'Save file imported.',
      importBad: 'Not a valid practice save.',
      resetDone: 'Progress reset.',
      confirmReset: 'Reset all project progress?',
      mark: 'Mark {title} complete',
      unmark: 'Unmark {title}',
      error: 'Could not load project data. Reload the page.',
      noProjects: 'No project cartridges yet.'
    },
    zh: {
      eyebrow: '练习专区 · 保存你的进度',
      title: '练习专区',
      sub: '完成真实项目，逐个勾选实验，把进度存在本地。完成一个项目后解锁源码下载。',
      hudProjects: '项目',
      hudExercises: '实验',
      hudArchive: '存档',
      hudStatus: '状态',
      projectsTitle: '项目卡带',
      projectsHint: '每个卡带都是 Cppuccino 书架上的真实项目，进度保存在此浏览器。',
      kicker: '项目 // 系统',
      kickerPlanned: '项目 // 规划中',
      saveTitle: '存档室',
      saveSub: '进度会自动保存在此浏览器。导出 JSON 存档可以迁移到另一个浏览器，导入即可恢复。',
      export: '导出存档 ↓',
      import: '导入存档 ↑',
      reset: '重置',
      footer: '进度只保存在本浏览器，没有账号、没有服务器、没有排行榜。',
      back: '返回笔记本 →',
      ready: '准备就绪',
      complete: '已完成',
      planned: '规划中',
      local: '本地',
      memory: '内存',
      labs: '实验',
      systems: '系统',
      plannedNote: '下一个项目会出现在这里。',
      readme: '说明 ↗',
      exercises: '练习 ↗',
      repo: '仓库 ↗',
      open: '打开 ↗',
      locked: '完成 {done}/{total} 后解锁下载',
      unlock: '下载压缩包 ↓',
      progress: '{done} / {total}',
      saved: '已保存到本地。',
      savedAt: '上次保存：{time}',
      storageUnavailable: '本地存储不可用。请使用“导出存档”保留副本。',
      exportDone: '存档已导出。',
      importDone: '存档已导入。',
      importBad: '不是有效的练习存档。',
      resetDone: '进度已重置。',
      confirmReset: '确定要重置所有项目进度吗？',
      mark: '将 {title} 标记为完成',
      unmark: '取消完成 {title}',
      error: '项目数据加载失败，请刷新页面。',
      noProjects: '暂时没有项目卡带。'
    }
  };

  var state = { done: {}, savedAt: null };
  var lang = 'en';
  var theme = 'arcade';
  var data = null;
  var storageOK = true;
  var toastTimer = null;

  var $ = function (id) { return document.getElementById(id); };
  var t = function (key) {
    return (TEXT[lang] && TEXT[lang][key]) || TEXT.en[key] || key;
  };
  var projectText = function (project, field) {
    if (lang === 'zh' && project[field + '_zh']) return project[field + '_zh'];
    return project[field] || '';
  };
  var el = function (tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  };

  function storageAvailable() {
    try {
      var key = '__cppuccino_practice_probe__';
      localStorage.setItem(key, '1');
      localStorage.removeItem(key);
      return true;
    } catch (_) {
      return false;
    }
  }

  function normalizeDone(raw) {
    var result = {};
    if (!raw || typeof raw !== 'object') return result;
    Object.keys(raw).forEach(function (projectId) {
      if (!Array.isArray(raw[projectId])) return;
      var list = [];
      raw[projectId].forEach(function (id) {
        if (typeof id === 'string' && list.indexOf(id) < 0) list.push(id);
      });
      result[projectId] = list;
    });
    return result;
  }

  function loadState() {
    storageOK = storageAvailable();
    if (!storageOK) return;
    try {
      var raw = JSON.parse(localStorage.getItem(STORE) || '{}');
      state.done = normalizeDone(raw.done);
      state.savedAt = typeof raw.savedAt === 'string' ? raw.savedAt : null;
    } catch (_) {
      state = { done: {}, savedAt: null };
    }
  }

  function saveState() {
    state.savedAt = new Date().toISOString();
    if (storageOK) {
      try {
        localStorage.setItem(STORE, JSON.stringify({
          version: 1,
          done: state.done,
          savedAt: state.savedAt
        }));
      } catch (_) {
        storageOK = false;
      }
    }
    updateSaveStatus();
  }

  function loadPreferences() {
    try {
      var savedLang = localStorage.getItem(LANG_KEY);
      if (savedLang === 'en' || savedLang === 'zh') lang = savedLang;
      var savedTheme = localStorage.getItem(THEME_KEY);
      if (savedTheme === 'arcade' || savedTheme === 'retro') theme = savedTheme;
    } catch (_) {}
  }

  function savePreferences() {
    try {
      localStorage.setItem(LANG_KEY, lang);
      localStorage.setItem(THEME_KEY, theme);
    } catch (_) {}
  }

  function doneIds(project) {
    return state.done[project.id] || [];
  }

  function isExerciseDone(project, exercise) {
    return doneIds(project).indexOf(exercise.id) >= 0;
  }

  function isProjectComplete(project) {
    if (project.status !== 'available' || !project.exercises.length) return false;
    return project.exercises.every(function (exercise) {
      return isExerciseDone(project, exercise);
    });
  }

  function projectCounts() {
    var projects = data && data.projects ? data.projects : [];
    var available = projects.filter(function (p) { return p.status === 'available'; });
    var complete = available.filter(isProjectComplete).length;
    var exercises = available.reduce(function (sum, p) { return sum + p.exercises.length; }, 0);
    var done = available.reduce(function (sum, p) {
      return sum + p.exercises.filter(function (e) { return isExerciseDone(p, e); }).length;
    }, 0);
    return { projects: available.length, complete: complete, exercises: exercises, done: done };
  }

  function updateHud() {
    var counts = projectCounts();
    $('hudProjects').textContent = counts.complete + ' / ' + counts.projects;
    $('hudExercises').textContent = counts.done + ' / ' + counts.exercises;
    $('hudArchive').textContent = storageOK ? t('local') : t('memory');
    $('hudStatus').textContent = counts.complete > 0 ? t('complete') : t('ready');
  }

  function updateSaveStatus() {
    var node = $('saveStatus');
    if (!node) return;
    node.classList.toggle('save-status--error', !storageOK);
    if (!storageOK) {
      node.textContent = t('storageUnavailable');
      return;
    }
    if (state.savedAt) {
      var when = new Date(state.savedAt);
      var formatted = isNaN(when.getTime()) ? state.savedAt : when.toLocaleString(lang === 'zh' ? 'zh-CN' : 'en');
      node.textContent = t('savedAt').replace('{time}', formatted);
    } else {
      node.textContent = t('saved');
    }
  }

  function toast(message) {
    var node = $('practiceToast');
    if (!node) return;
    node.textContent = message;
    node.classList.add('is-visible');
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      node.classList.remove('is-visible');
    }, 2400);
  }

  function toggleExercise(project, exercise) {
    var list = doneIds(project).slice();
    var index = list.indexOf(exercise.id);
    if (index >= 0) list.splice(index, 1);
    else list.push(exercise.id);
    state.done[project.id] = list;
    saveState();
    render();
  }

  function makeLink(text, href, className) {
    var link = el('a', className, text);
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener';
    return link;
  }

  function renderExercise(project, exercise) {
    var done = isExerciseDone(project, exercise);
    var row = el('li', 'exercise');
    var check = el('button', 'exercise-check');
    check.type = 'button';
    check.setAttribute('aria-pressed', done ? 'true' : 'false');
    check.setAttribute('aria-label',
      t(done ? 'unmark' : 'mark').replace('{title}', projectText(exercise, 'title')));
    check.addEventListener('click', function () {
      toggleExercise(project, exercise);
    });

    var body = el('div', 'exercise-body');
    var title = makeLink(projectText(exercise, 'title'), exercise.url, 'exercise-title');
    var note = el('span', 'exercise-note', projectText(exercise, 'note'));
    body.appendChild(title);
    body.appendChild(note);

    var open = makeLink(t('open'), exercise.url, 'exercise-open');
    row.appendChild(check);
    row.appendChild(body);
    row.appendChild(open);
    return row;
  }

  function renderProject(project) {
    var card = el('article', 'project-card');
    var complete = isProjectComplete(project);

    if (complete) card.classList.add('project-card--complete');
    if (project.status === 'planned') card.classList.add('project-card--planned');

    var head = el('div', 'project-head');
    var heading = el('div');
    var kicker = el('p', 'project-kicker',
      project.status === 'available' ? t('kicker') : t('kickerPlanned'));
    var title = el('h2', 'project-title', projectText(project, 'title'));
    heading.appendChild(kicker);
    heading.appendChild(title);
    head.appendChild(heading);

    var status = el('span', 'project-status',
      project.status === 'available' ? (complete ? t('complete') : t('ready')) : t('planned'));
    if (project.status === 'available') status.classList.add('project-status--ready');
    if (complete) status.classList.add('project-status--complete');
    head.appendChild(status);
    card.appendChild(head);

    card.appendChild(el('p', 'project-summary', projectText(project, 'summary')));

    if (project.status !== 'available') {
      card.appendChild(el('p', 'project-placeholder', t('plannedNote')));
      return card;
    }

    var meta = el('div', 'project-meta');
    meta.appendChild(el('span', 'project-tag', project.exercises.length + ' ' + t('labs')));
    meta.appendChild(el('span', 'project-tag', t('systems')));
    meta.appendChild(el('span', 'project-tag', 'C++20'));
    card.appendChild(meta);

    var done = doneIds(project).filter(function (id) {
      return project.exercises.some(function (exercise) { return exercise.id === id; });
    }).length;
    var total = project.exercises.length;
    var pct = total ? Math.round((done / total) * 100) : 0;
    var progress = el('div', 'project-progress');
    progress.appendChild(el('strong', '', t('progress').replace('{done}', done).replace('{total}', total)));
    var meter = el('span', 'meter');
    var fill = el('span');
    fill.style.width = pct + '%';
    meter.appendChild(fill);
    progress.appendChild(meter);
    progress.appendChild(el('span', '', pct + '%'));
    card.appendChild(progress);

    var actions = el('div', 'project-actions');
    actions.appendChild(makeLink(
      t('readme'),
      projectText(project, 'readme'),
      'project-readme-link'
    ));
    actions.appendChild(makeLink(
      t('exercises'),
      projectText(project, 'exercises_doc'),
      'project-readme-link'
    ));
    actions.appendChild(makeLink(t('repo'), project.repo, 'project-readme-link'));

    if (complete) {
      var download = makeLink(t('unlock'), project.download, 'practice-btn practice-btn--primary');
      download.setAttribute('download', '');
      actions.appendChild(download);
    } else {
      var locked = el('button', 'practice-btn', t('locked')
        .replace('{done}', done)
        .replace('{total}', total));
      locked.type = 'button';
      locked.disabled = true;
      actions.appendChild(locked);
    }
    card.appendChild(actions);

    var list = el('ul', 'exercise-list');
    project.exercises.forEach(function (exercise) {
      list.appendChild(renderExercise(project, exercise));
    });
    card.appendChild(list);
    return card;
  }

  function render() {
    var host = $('projects');
    if (!host) return;
    host.innerHTML = '';
    if (!data) return;
    if (!data.projects || !data.projects.length) {
      host.appendChild(el('p', 'practice-note', t('noProjects')));
      return;
    }
    data.projects.forEach(function (project) {
      host.appendChild(renderProject(project));
    });
    updateHud();
  }

  function applyChrome() {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.lang = lang;
    document.documentElement.setAttribute('lang', lang === 'zh' ? 'zh-CN' : 'en');
    $('themeBtn').textContent = theme === 'arcade' ? 'RETRO' : 'ARCADE';
    $('langBtn').textContent = lang === 'en' ? '中文' : 'EN';
    document.querySelectorAll('[data-i18n]').forEach(function (node) {
      node.textContent = t(node.getAttribute('data-i18n'));
    });
    document.title = (lang === 'zh' ? '练习专区 — Cppuccino' : 'Practice Zone — Cppuccino');
    updateHud();
    updateSaveStatus();
  }

  function exportSave() {
    var payload = {
      version: 1,
      exportedAt: new Date().toISOString(),
      done: state.done
    };
    var blob = new Blob([JSON.stringify(payload, null, 2) + '\n'], {
      type: 'application/json'
    });
    var url = URL.createObjectURL(blob);
    var link = document.createElement('a');
    var stamp = new Date().toISOString().slice(0, 10);
    link.href = url;
    link.download = 'cppuccino-practice-save-' + stamp + '.json';
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    toast(t('exportDone'));
  }

  function importSave(file) {
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var parsed = JSON.parse(String(reader.result || ''));
        var done = parsed && parsed.done ? normalizeDone(parsed.done) : null;
        if (!done) throw new Error('bad shape');
        state.done = done;
        saveState();
        render();
        toast(t('importDone'));
      } catch (_) {
        toast(t('importBad'));
      }
      $('importFile').value = '';
    };
    reader.onerror = function () {
      toast(t('importBad'));
      $('importFile').value = '';
    };
    reader.readAsText(file);
  }

  function resetProgress() {
    if (!window.confirm(t('confirmReset'))) return;
    state.done = {};
    state.savedAt = null;
    if (storageOK) {
      try {
        localStorage.setItem(STORE, JSON.stringify({ version: 1, done: {}, savedAt: null }));
      } catch (_) {
        storageOK = false;
      }
    }
    render();
    updateSaveStatus();
    toast(t('resetDone'));
  }

  loadPreferences();
  loadState();
  applyChrome();

  $('themeBtn').addEventListener('click', function () {
    theme = theme === 'arcade' ? 'retro' : 'arcade';
    savePreferences();
    applyChrome();
  });
  $('langBtn').addEventListener('click', function () {
    lang = lang === 'en' ? 'zh' : 'en';
    savePreferences();
    applyChrome();
    render();
  });
  $('exportBtn').addEventListener('click', exportSave);
  $('importFile').addEventListener('change', function (event) {
    importSave(event.target.files && event.target.files[0]);
  });
  $('resetBtn').addEventListener('click', resetProgress);

  fetch('./projects.json')
    .then(function (response) {
      if (!response.ok) throw new Error(String(response.status));
      return response.json();
    })
    .then(function (json) {
      data = json;
      applyChrome();
      render();
    })
    .catch(function () {
      $('projects').textContent = t('error');
    });
})();
