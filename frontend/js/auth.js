// Хранение токена входа в браузере и проверка, что пользователь вошёл.
function saveSession(token, login) {
  localStorage.setItem('token', token);
  localStorage.setItem('login', login);
}

function logout() {
  localStorage.removeItem('token');
  localStorage.removeItem('login');
  location.href = 'login.html';
}

// Возвращает true, если пользователь вошёл; иначе отправляет на страницу входа.
function requireAuth() {
  if (!localStorage.getItem('token')) {
    location.href = 'login.html';
    return false;
  }
  return true;
}
