// Вспомогательные функции интерфейса.
// Весь текст добавляется как текстовые узлы (не через innerHTML): это защита от XSS.
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, k === 'draggable' ? 'true' : '');
    else if (v !== false && v != null) el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c != null && c !== false) el.append(c);
  }
  return el;
}

function params() {
  return new URLSearchParams(location.search);
}

function showMessage(box, text, type) {
  box.replaceChildren(h('div', { class: 'msg ' + (type || 'error') }, text));
}

function clearMessage(box) {
  box.replaceChildren();
}

const ROLE_NAMES = { owner: 'Владелец', write: 'Редактирование', read: 'Чтение' };

const ACTION_NAMES = {
  board_created: 'Создана доска',
  board_deleted: 'Удалена доска',
  column_created: 'Создана колонка',
  column_updated: 'Переименована колонка',
  column_deleted: 'Удалена колонка',
  card_created: 'Создана карточка',
  card_updated: 'Изменена карточка',
  card_moved: 'Перемещена карточка',
  card_deleted: 'Удалена карточка',
  permission_granted: 'Выдано право',
  permission_revoked: 'Отозвано право',
};

function actionKind(action) {
  if (action.endsWith('_created')) return 'create';
  if (action.endsWith('_deleted')) return 'delete';
  if (action === 'card_moved') return 'move';
  if (action.startsWith('permission')) return 'perm';
  return 'change';
}

function renderNav(active) {
  const links = [
    ['my-boards.html', 'Мои доски'],
    ['shared-boards.html', 'Доступные мне'],
    ['board-new.html', 'Создать доску'],
    ['audit.html', 'Журнал действий'],
  ];
  const login = localStorage.getItem('login') || '';
  document.getElementById('nav').append(
    h('a', { class: 'brand', href: 'my-boards.html' },
      h('span', { class: 'brand-mark' }, h('i'), h('i'), h('i')), 'Канбан'),
    h('nav', { class: 'links' },
      ...links.map(([href, text]) => h('a', { href, class: href === active ? 'active' : '' }, text))),
    h('span', { class: 'spacer' }),
    h('span', { class: 'avatar' }, (login[0] || '?').toUpperCase()),
    h('span', { class: 'user' }, login),
    h('button', { class: 'btn secondary small', onclick: logout }, 'Выйти'),
  );
}
